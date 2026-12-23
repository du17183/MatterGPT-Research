"""Certify complete finite C3 edge orbits and measure raw AR probabilities."""
from collections import Counter
import gzip
from time import perf_counter

import numpy as np
from scipy.special import logsumexp
import torch
from torch.nn import functional as F

from common251 import *

def historical():
    source=E/"P29_serialization_cfg"
    train=load(source/"data/train_views.json")
    val=load(source/"data/validation_views.json")
    flags=rows(source/"data/view_reconciliation.csv")
    bad=rows(source/"data/historical_11_view_pairs.csv")
    keys=("train_views.json","validation_views.json","view_reconciliation.csv","historical_11_view_pairs.csv","view_lock.json")
    t=sum(bool(r["alternate"]) for r in train)
    assert len(train)==1847 and t==1734 and len(val)==238 and len(bad)==11
    all_conditions=Counter((q["split"],q["eligible_training_view"],q["same_group_geometry_certified"]) for q in flags)
    kept=Counter(q["exclusion"] for q in flags if str(q["eligible_training_view"]).lower() not in ("true","1"))
    for data in (train,val):
        for item in data:
            choices=[item["canonical"]["slices"]]+[q["slices"] for q in item["alternate"]]
            assert len({len(x.split()) for x in choices})==1
    j={}
    for folder,path in (("P29_serialization_cfg","reports/P29_decision.md"),
              ("P63_eml_multiseed_mechanism_attribution","reports/P63_final_decision.md"),
              ("P105_equivalence_class_marginal_likelihood","reports/P105_final_decision.md"),
              ("P225_P246_twenty_algorithm_discovery","I09_equivalence_marginal/cpu_check.json"),
              ("P225_P246_twenty_algorithm_discovery","I03_gradient_conflict/cpu_check.json")):
        p=E/folder/path
        j[str(p)]=sha(p)
    return dict(train_groups=len(train),admitted_alt_groups=t,validation_groups=len(val),
        recovered_alt_views=sum(len(r["alternate"]) for r in train),negative_pairs=len(bad),
        anomaly_groups=sorted({r["group"] for r in bad}),
        reconciliation={" / ".join(k):v for k,v in all_conditions.items()},
        exclusions=dict(kept),assets={str(source/"data"/p):sha(source/"data"/p) for p in keys}|j)

def orbit(r):
    edges=arr_edges(r["raw_edges"])
    atoms=tuple(r["atoms"])
    if len(edges)<3:
        return [(atoms,edges)]
    head=edges[:3]
    return list(dict.fromkeys((atoms,head[k:]+head[:k]+edges[3:]) for k in range(3)))

def valid_orbit(r):
    from gain179 import as_words,C2
    from edges123 import parse_raw,effective
    original=arr_edges(r["raw_edges"])
    named=orbit(r)
    expected=set(effective(original))
    atoms=tuple(r["atoms"])
    assert all(v[0]==atoms for v in named)
    accepted=[]
    for sy,edges in named:
        assert Counter(original)==Counter(edges)
        word=as_words((),sy,edges)
        tok=[ar.rng_vocab[w] for w in word]+[ar.EOS]
        used,reparse=parse(tok,check=True)
        string=" ".join(word)
        who,actual,_=parse_raw(string)
        if tuple(actual)!=edges or who!=sy or reparse!=edges or set(effective(actual))!=expected:
            raise ValueError("Identity or gain-graph mismatch")
        if not C2.native(string):
            raise ValueError("native chart rejected")
        accepted.append(tok)
    assert len(accepted)==len({tuple(x) for x in accepted})
    if len({len(x) for x in accepted})!=1:
        raise ValueError("Unequal length orbit")
    return accepted

def scores(model,groups,prop):
    n=max(map(len,groups))
    a=torch.tensor([[ar.BOS,*s[:-1],*([ar.EOS]*(n-len(s)))] for s in groups])
    y=torch.tensor([[*s,*([-100]*(n-len(s)))] for s in groups])
    p=torch.tensor(prop,dtype=torch.float32)
    full=net_logits(model,a,p).double().log_softmax(-1)
    fields=full.gather(-1,y.clamp(min=0)[...,None]).squeeze(-1)
    return fields.masked_fill(y==-100,0.).sum(-1).cpu().numpy()

def numerical():
    z=torch.tensor([-3.,-4.,-5.],dtype=torch.float64,requires_grad=True)
    loss=-torch.logsumexp(z,0)
    grad,=torch.autograd.grad(loss,z)
    assert torch.allclose(grad,-z.softmax(0),atol=1e-13)
    p=np.exp(z.detach().numpy())
    q=np.array([.4,.35,.25])
    independent=np.array([p[i]/q[i] for i in range(3)])
    assert np.isclose(sum(q*independent),sum(p))
    assert float((q*np.log(independent)).sum())<float(np.log(p.sum()))
    k=3
    choices=np.indices((3,)*k).reshape(k,-1).T
    effect=independent[choices].mean(-1)
    pr=q[choices].prod(-1)
    assert np.isclose(np.sum(effect*pr),p.sum())
    return dict(gradients=grad.tolist(),full=float(p.sum()),mean_is=float(np.sum(effect*pr)),
              log_bias=float(np.sum(np.log(effect)*pr)-np.log(p.sum())),support=3,q=q.tolist())

def audit():
    lock()
    cfg_threads(4)
    started=perf_counter()
    history=historical()
    dump(A/"historical_receipt.json",history)
    label=np.load(LABELS)
    prop=properties(label)
    all_rows=list(read_rows())
    panel={name:held(label[name],all_rows,n,"P251 "+name+" cyclic")
       for name,n in (("Train",768),("Validation",384))}
    assert not {composition(all_rows[i]["atoms"]) for i in panel["Train"]}&{composition(all_rows[i]["atoms"]) for i in panel["Validation"]}
    seen={}
    cls=[]
    track=[]
    n_failed=Counter()
    for split,chosen in panel.items():
        for i in chosen:
            r=all_rows[i]
            reason=""
            try:
                accepted=valid_orbit(r)
                if len(accepted)<2:
                    raise ValueError("single algebraic member after deduplication")
            except (RuntimeError,ValueError,IndexError) as error:
                accepted=[]
                reason=repr(error)
                n_failed[split]+=1
            sha_class=key("P251 only a source-specific edge-rotation orbit",r["id"],r["CIF_sha"])
            for j,t in enumerate(accepted):
                h=key(t)
                if h in seen and seen[h]!=r["CIF_sha"]:
                    raise RuntimeError(f"same sequence different CIF source: {h}")
                seen[h]=r["CIF_sha"]
                cls.append(dict(split=split,i=i,structure_id=r["id"],source_cif_sha=r["CIF_sha"],
                  source_tuple_sha=r["tuple_sha"],composition=r["composition"],equivalence_class_id=sha_class,
                  sequence_id=h,is_canonical=j==0,tokens_json=list(t),view_method="rotate first three complete edge events",
                  q_view=1/len(accepted),tokens_with_eos=len(t),certification="CIF lineage + exact atom order + oriented gain multiset + C2 + native parser"))
            track.append(dict(split=split,i=i,id=r["id"],eligible=len(accepted)>0,
                orbit_complete_members=len(accepted),maximum_algebraic_candidates=3,
                class_id=sha_class,full_crystal_class_coverage="unknown",failure=reason,tokens=accepted))
    assert cls
    write_csv(A/"P251_Equivalence_Class_Manifest.csv",cls)
    write_csv(A/"P251_Exact_View_Coverage.csv",[{k:v for k,v in r.items() if k!="tokens"} for r in track])
    dump(D/"eaml_orbits.json",track)
    sidelist=[r for r in track if r["eligible"]]
    fitted=ar.load(CP,"cpu")
    stats=[]
    estimated=[]
    rng=np.random.default_rng(251255)
    with torch.inference_mode():
        for t in range(0,len(sidelist),8):
            grain=sidelist[t:t+8]
            groups=[v for a in grain for v in a["tokens"]]
            pp=[prop[a["i"]] for a in grain for _ in a["tokens"]]
            z=scores(fitted,groups,pp)
            j=0
            for a in grain:
                n=len(a["tokens"])
                arr=z[j:j+n]
                j+=n
                logmass=float(logsumexp(arr))
                w=np.exp(arr-logmass)
                stats.append(dict(split=a["split"],structure_id=a["id"],n_views=n,length=len(a["tokens"][0]),
                    log_canonical=float(arr[0]),log_exact_mass=logmass,multiview_mean_nll=-float(arr.mean()),
                    canonical_nll=-float(arr[0]),exact_likelihood_nll=-logmass,
                    exact_minus_max=logmass-float(max(arr)),ess=1/float((w*w).sum()),
                    max_posterior=float(w.max()),chosen_winner=int(arr.argmax()),raw_log_probs=arr.tolist()))
                for k in (1,2,3,8,32):
                    counts=rng.multinomial(k,np.ones(n)/n,size=2000)
                    ratios=(counts@(n*w))/k
                    logratio=np.log(np.maximum(ratios,np.finfo(float).tiny))
                    estimated.append(dict(split=a["split"],id=a["id"],K=k,mean_is_over_true=float(ratios.mean()),
                        log_relative_bias=float(logratio.mean()),variance_is_over_mass=float(np.var(ratios)),
                        expected_relative_variance=float((n*(w*w).sum()-1)/k),
                        mean_unique_support=float((counts>0).sum(-1).mean())/n))
            assert j==len(z)
    write_csv(A/"P251_Likelihood_Comparison.csv",stats)
    write_csv(A/"P251_Importance_Estimates.csv",estimated)
    combined={}
    for split in panel:
        q=[r for r in stats if r["split"]==split]
        likelihood_wins=[r["ess"]>=1.2 for r in q]
        combined[split]=dict(eligible=len(q),planned=len(panel[split]),coverage=len(q)/len(panel[split]),
            ess_ge_12=int(sum(likelihood_wins)),share_ess_ge_12=float(np.mean(likelihood_wins)),
            ess_median=float(np.median([r["ess"] for r in q])),
            mean_logmass_minus_best=float(np.mean([r["exact_minus_max"] for r in q])),
            n_can_wins=sum(r["chosen_winner"]==0 for r in q),
            min_len=min(r["length"] for r in q),max_len=max(r["length"] for r in q))
    qualified=all(q["coverage"]>=.9 and q["share_ess_ge_12"]>=.1 for q in combined.values())
    dump(A/"eaml_gate.json",dict(go=qualified,parts=combined,numerical=numerical(),seconds=perf_counter()-started,
                              failures=n_failed,model_sha=sha(CP),no_full_class=True))
    print("EAML",qualified,combined,flush=True)

if __name__=="__main__":
    audit()
