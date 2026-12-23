"""Paired real-prefix mixed-precision and random-tape experiments."""
from collections import Counter
import copy
import csv
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import torch


def certificate(mid, radius, u, legal):
    """Sufficient intervals for a fixed top-k, top-p and increasing-token-ID CDF."""
    live=np.asarray(sorted(legal),dtype=int)
    if len(live)==1:
        return int(live[0])
    z=mid[live]
    local=np.argsort(-z,kind="stable")
    guard=2.0*radius
    if len(local)>50:
        if z[local[49]]-z[local[50]]<=guard:
            return None
        local=local[:50]
    ids=live[local]
    ordered=z[local]
    exp=np.exp(ordered-ordered[0])
    n=len(ids)
    nucleus=min(n,int(np.searchsorted(np.cumsum(exp)/exp.sum(),.9,side="right"))+1)

    def probability(left,right):
        ratio=np.exp(guard)
        if left==0:
            return 0.,0.
        if right==0:
            return 1.,1.
        return left/(left+right*ratio),left*ratio/(left*ratio+right)

    for boundary in (nucleus-1,nucleus):
        if boundary==0 or boundary==n:
            continue
        if ordered[boundary-1]-ordered[boundary]<=guard:
            return None
        lo,hi=probability(exp[:boundary].sum(),exp[boundary:].sum())
        if (boundary==nucleus and lo<=.900002) or (boundary<nucleus and hi>=.899998):
            return None
    ids=ids[:nucleus]
    exp=exp[:nucleus]
    order=np.argsort(ids,kind="stable")
    ids=ids[order]
    exp=exp[order]
    t=min(len(ids)-1,int(np.searchsorted(np.cumsum(exp)/exp.sum(),u,side="right")))
    before=probability(exp[:t].sum(),exp[t:].sum())[1]
    after=probability(exp[:t+1].sum(),exp[t+1:].sum())[0]
    if u-before<=2e-6 or after-u<=2e-6:
        return None
    return int(ids[t])


def run(model,device,source,roster,systems,grammar,masker,Prefix,filtered,draw,output,seed,sync):
    rng=np.random.default_rng(seed)
    rows=[]
    sampling=[]
    archive=[]
    reduced={name:copy.deepcopy(model).to(dtype=dtype).eval() for name,dtype in
             (("FP16",torch.float16),("BF16",torch.bfloat16))}
    originals={**reduced,"FP32":model}
    with torch.inference_mode():
        for pool_file in sorted(source.glob("pool_*.json")):
            data=json.loads(pool_file.read_bytes())
            for item in [r for r in data["requests"] if r["native_parse"]][:4]:
                target=roster[item["target_id"]]
                seq=[grammar.itos[grammar.stoi[">"]]]+item["slices"].split()
                first=next(i for i,t in enumerate(seq) if t.isdecimal())+1
                widths=sorted({first,min(first+3,len(seq)-1),min(first+20,len(seq)-1),
                               min(first+60,len(seq)-1),len(seq)-1})
                phase=systems.index(target["phase"])
                for width in widths:
                    sample=f"{item['request_id']}:{width}"
                    ids=torch.tensor([[grammar.stoi[t] for t in seq[:width]]],device=device)
                    mask=Prefix(grammar)
                    for token in seq[1:width]:
                        mask.append(token)
                    legal=tuple(sorted(masker.allowed_ids(mask,416-width)))
                    if not legal:
                        continue
                    u=float(rng.random())
                    energy=float(target["property"])
                    valid_mask=torch.zeros((1,len(grammar.stoi)),device=device,dtype=torch.bool)
                    valid_mask[0,list(legal)]=True

                    def evaluate(net, prop):
                        dt=net.pos_emb.dtype
                        feature=torch.tensor([[prop]],dtype=dt,device=device)
                        sym=torch.eye(7,dtype=dt,device=device)[[phase]]
                        sync()
                        t=perf_counter()
                        logits=net(ids,prop=feature,sym=sym)[0][0,-1,:].float()
                        sync()
                        return logits,perf_counter()-t

                    def distribution(logit):
                        limit=filtered((logit[None]/.9).masked_fill(~valid_mask,-torch.inf),50,.9)
                        return torch.softmax(limit,dim=-1)

                    values={key:evaluate(net,energy) for key,net in originals.items()}
                    ref,rt=values["FP32"]
                    probs=distribution(ref)
                    correct=int(draw(probs,torch.tensor([u],dtype=torch.float64,device=device))[0])
                    ref_z=(ref/.9).cpu().double().numpy()
                    for precision in reduced:
                        lo,seconds=values[precision]
                        q=distribution(lo)
                        observed=int(draw(q,torch.tensor([u],dtype=torch.float64,device=device))[0])
                        lower_z=(lo/.9).cpu().double().numpy()
                        d=float(np.max(np.abs(ref_z[list(legal)]-lower_z[list(legal)])))
                        for radius in (.002,.01,.05,max(.000001,d*1.001)):
                            predicted=certificate(lower_z,radius,u,legal)
                            rows.append(dict(case=sample,target=target["structure_group"],tokens=width,
                                             legal=len(legal),precision=precision,max_logit_error=d,
                                             radius=radius,actual_within_bound=d<=radius,certified=predicted is not None,
                                             certified_same=predicted==correct if predicted is not None else None,
                                             direct_same=observed==correct,distribution_TV=float((probs-q).abs().sum()/2),
                                             ref_forward_s=rt,approx_forward_s=seconds))
                    # Study the variance of probability differences for one real token event.
                    second,_=evaluate(model,energy+.25)
                    p0=probs[0].cpu().double().numpy()
                    p1=distribution(second)[0].cpu().double().numpy()
                    nonzero=np.flatnonzero(p0>0)
                    event=set(nonzero[np.argsort(-p0[nonzero])[:max(1,len(nonzero)//3)]].tolist())
                    u0=rng.random(1024)
                    u1=rng.random(1024)

                    def event_draw(prob,uvec):
                        cdf=np.cumsum(prob)
                        chosen=np.searchsorted(cdf, uvec*cdf[-1],side="right")
                        return np.isin(chosen,list(event)).astype(float)

                    b=event_draw(p0,u0)
                    shared=event_draw(p1,u0)-b
                    independent=event_draw(p1,u1)-b
                    sampling.append(dict(case=sample,tokens=width,target=target["structure_group"],
                                         actual_effect=float(p1[list(event)].sum()-p0[list(event)].sum()),
                                         common_variance=float(shared.var()),independent_variance=float(independent.var())))
                    archive.append(dict(case=sample,tokens=width,reference_choice=correct,tested=len(legal)))
    output.mkdir(parents=True,exist_ok=True)
    for filename,data in (("precision_certificates.csv",rows),("common_random.csv",sampling),
                          ("prefix_manifest.csv",archive)):
        with (output/filename).open("w") as f:
            w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator="\n")
            w.writeheader()
            w.writerows(data)
    false_certified=[x for x in rows if x["actual_within_bound"] and x["certified"] and not x["certified_same"]]
    assert not false_certified
    (output/"scope.json").write_text(json.dumps(dict(prefixes=len(archive),interval_tests=len(rows),
        false_certified_under_observed_bound=len(false_certified),
        scope="real logit pairs with oracle checked intervals; no a priori whole-model floating-point error bound or full rollout",
        variance_scope="matched identical prefixes and one selected token-set event; not variance of delivered CIFs"),indent=2)+"\n")
