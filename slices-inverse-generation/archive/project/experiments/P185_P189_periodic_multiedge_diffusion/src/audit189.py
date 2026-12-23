"""Audit frozen B1 endpoints, control conditional dependencies, and probe the frozen model."""
from collections import Counter, defaultdict
import csv
from itertools import combinations
import json
import math
from pathlib import Path
import numpy as np
from data189 import ROOT, D, OLD, VIEW, P185, PAIRS, GAINS, GID, seed, read_rows, edges, write_csv, dump

def pack():
    rows=list(read_rows())
    cfg=json.loads((D/"domain.json").read_text())
    x=np.load(D/"channels.npz")
    atoms=x["atoms"]
    channels=np.unpackbits(x["graph"],axis=-1,count=27).astype(bool)
    return rows,cfg,atoms,channels


def run_failures():
    data=[json.loads(line) for line in (VIEW/"B1_raw.jsonl").open()]
    src=VIEW/"p96_shared_recovery/B1/endpoint_records.json"
    outcome={r["request"]:r for r in json.loads(src.read_text())}
    assert len(data)==512 and len(outcome)==512
    from gain179 import forest_form, subgroup
    out=[]
    all_rows=[]
    for r in data:
        g=outcome[r["request"]]["geometry"]
        keep=g["valid"]
        n=len(outcome[r["request"]].get("atom_labels",[]))
        if not n:
            n=len(next(x["atoms"] for x in read_rows() if x["id"]==r["target_id"]))
        graph=tuple((u,v,tuple(t)) for u,v,t in r["graph"])
        counts=Counter((u,v) for u,v,t in graph)
        degrees=Counter(u for a,b,t in graph for u in (a,b))
        _,comps,winds=forest_form(n,graph)
        rank=len(subgroup(tuple(t for c in winds.values() for t in c))[1])
        atom_coverage=len(degrees)==n
        if r["status"]=="EVENT_PROPOSALS_EXHAUSTED":
            code="F02"
        elif not r["serialized"]:
            code="F10"
        elif not r["C2"]:
            code="F11"
        elif not r["native"]:
            code="F14"
        elif g["status"]=="GEOMETRY_REJECTED":
            code="F13"
        elif not keep:
            code="F12"
        else:
            code="PASS"
        detail=dict(request=r["request"],target=r["target_id"],n=n,edges=len(graph),groups=len(counts),
            multiedge=sum(k>1 for k in counts.values()),max_mult=max(counts.values(),default=0),
            graph_ready=r["status"]!="EVENT_PROPOSALS_EXHAUSTED",degree_min=min((degrees[i] for i in range(n)),default=0),
            components=len(set(comps)),rank=rank,zero_self=sum(u==v and not any(t) for u,v,t in graph),
            atom_coverage=atom_coverage,duplicated_signed=len(set(graph))!=len(graph),
            status=r["status"],C2=r["C2"],native=r["native"],P96_status=g["status"],P96_receipt=g.get("source_path"),
            duplicate_rejections=r["reject_dup"],consumed_proposals=r["proposals"],primary_code=code,
            causally_attributed_multiedge=False,reason=g.get("reason"))
        all_rows.append(detail)
        if not keep:
            out.append(detail)
    assert len(out)==57
    write_csv(P185/"P185_57_Failure_Cases.csv",out)
    write_csv(P185/"P185_All_B1_Endpoints.csv",all_rows)
    return dict(failure_stages=dict(Counter(z["primary_code"] for z in out)), count=len(out))


def fit_stats(iterations=240):
    from sklearn.feature_extraction import DictVectorizer
    from sklearn.linear_model import LogisticRegression
    rows, cfg, atoms, x=pack()
    tr=cfg["indices"]["Train"]
    val=cfg["indices"]["Validation"]
    ids=[i for i in sorted(tr,key=lambda i:seed("P185 condition",rows[i]["id"]))[:8000]]
    order=ids+val
    features=[]; labels=[]; admission=[]
    count_list=Counter(); set_freq=Counter(); pair_stats=Counter()
    marginal=np.zeros(27,dtype=np.int64)
    co=np.zeros((27,27),dtype=np.int64)
    num_pairs=0
    for i in tr:
        n=int(np.count_nonzero(atoms[i]))
        arr=x[i,:n*(n+1)//2]
        cardinality=arr.sum(axis=1)
        degrees=np.zeros(n,int)
        for ((u,v),c) in zip(PAIRS,cardinality):
            degrees[u]+=c
            degrees[v]+=c
        for p,((u,v),c) in enumerate(zip(PAIRS,cardinality)):
            sy=tuple(sorted((rows[i]["atoms"][u],rows[i]["atoms"][v])))
            count_list["all",str(int(c))]+=1
            count_list["nodes",f"{n}/{c}"]+=1
            count_list["rank",f"{len(rows[i]['SNF'])}/{c}"]+=1
            count_list["outside_degree",f"{min(8,int(degrees[u]-c*(1+(u==v))))}/{min(8,int(degrees[v]-c*(1+(u==v))))}/{c}"]+=1
            pair_stats[sy,int(c)]+=1
            if c:
                set_freq[tuple(np.flatnonzero(arr[p]))]+=1
        ti=arr.astype(np.int64)
        marginal+=ti.sum(0)
        co+=ti.T@ti
        num_pairs+=len(arr)
    if iterations==240:
        write_csv(P185/"P185_MultiEdge_Statistics.csv",[
        dict(kind=k,feature=v,count=c) for (k,v),c in sorted(count_list.items())]+
        [dict(kind="element_pair",feature=f"{p[0]}-{p[1]}/{k}",count=v) for (p,k),v in sorted(pair_stats.items())]+
        [dict(kind="label",feature=str(GAINS[i]),count=int(marginal[i]),prob=float(marginal[i]/num_pairs)) for i in range(27)]+
        [dict(kind="cooccurs",feature=f"{GAINS[i]}/{GAINS[j]}",count=int(co[i,j]),prob=float(co[i,j]/num_pairs),
              conditional=float(co[i,j]/marginal[i]) if marginal[i] else "") for i,j in combinations(range(27),2)])
    for i in order:
        r=rows[i]
        n=int(np.count_nonzero(atoms[i]))
        arr=x[i,:n*(n+1)//2]; K=arr.sum(1)
        deg=np.zeros(n,dtype=int)
        for (u,v),c in zip(PAIRS,K):
            deg[u]+=c
            deg[v]+=c
        rng=np.random.default_rng(seed("target pair and probe",r["id"]))
        elements=r["atoms"]; comp=Counter(elements)
        selected=rng.choice(len(arr),min(24,len(arr)),replace=False)
        for p in selected:
            u,v=PAIRS[p]; a,b=sorted((elements[u],elements[v]))
            for response in rng.choice([4,10,12,14,16,22],2,replace=False):
                gamma=bool(arr[p,13])
                k=int(K[p])
                delta=2 if u==v else 1
                q=dict(el_a=a,el_b=b,elpair=a+"_"+b,self=float(u==v),node_n=n/20,
                       f_a=comp[a]/n,f_b=comp[b]/n,entropy=-sum((q/n)*math.log(q/n) for q in comp.values()),
                       cardinal_elem=len(comp)/5,degree0=(deg[u]-delta*k)/12,degree1=(deg[v]-delta*k)/12,
                       y_position=str(response),position_pair=str(response)+a+b)
                features.append(q)
                labels.append(arr[p,response])
                admission.append((i,response,gamma))
    train_ids=set(ids)
    fit=np.array([i in train_ids for i,_,_ in admission])
    xmat=DictVectorizer().fit_transform(features)
    gi=np.array([g for _,_,g in admission],np.float64)
    r_label=np.array([k for _,k,_ in admission])
    from scipy.sparse import csr_matrix,hstack
    extra=csr_matrix(np.column_stack([gi,*[gi*(r_label==j) for j in [4,10,12,14,16,22]]]))
    label=np.array(labels,dtype=int)
    errors=[]; solver_iters=[]
    for design in (xmat,hstack([xmat,extra],format="csr")):
        model=LogisticRegression(C=1,max_iter=iterations,tol=1e-6).fit(design[fit],label[fit])
        solver_iters.append(int(model.n_iter_[0]))
        pred=np.clip(model.predict_proba(design[~fit])[:,1],1e-12,1-1e-12)
        errors.append(np.where(label[~fit],-np.log(pred),-np.log1p(-pred)))
    improvement=errors[0]-errors[1]
    sections=defaultdict(list)
    for (i,resp,g),p in zip((s for s,f in zip(admission,fit,strict=True) if not f),improvement,strict=True):
        sections[rows[i]["composition"]].append(p)
    blocks=np.array([np.mean(z) for z in sections.values()])
    rng=np.random.default_rng(185189)
    means=np.concatenate([blocks[rng.integers(len(blocks),size=(512,len(blocks)))].mean(1) for _ in range(40)])[:20000]
    common={v for v,k in set_freq.items() if k>=2}
    unseen_k=Counter()
    for i in val:
        n=len(rows[i]["atoms"])
        arr=x[i,:n*(n+1)//2]
        for p in arr:
            q=tuple(np.flatnonzero(p))
            if q:
                unseen_k["total"]+=1
                unseen_k["unseen"]+=q not in set_freq
                unseen_k["lt2"]+=q not in common
    details=dict(solver_iterations=solver_iters,train_graphs=len(ids),val_graphs=len(val),composition_clusters=len(blocks),train_probes=int(fit.sum()),
        hold_probes=int((~fit).sum()),positive_rate=float(label[~fit].mean()),unconditional_nll=float(np.mean(errors[0])),
        conditional_nll=float(np.mean(errors[1])),cluster_mean_nll_gain=float(blocks.mean()),
        cluster_nll_gain_CI=np.quantile(means,[.025,.975]).tolist(),
        train_group_sets=len(set_freq),train_pairs=num_pairs,validation_set_coverage=unseen_k)
    dest="conditional_stats.json" if iterations==240 else "conditional_stats_solver_check.json"
    dump(P185/dest,details)
    return details


def diag():
    import torch
    from model184 import EventDenoiser,Spec
    from sample184 import get_model
    torch.set_num_threads(2)
    rows, cfg, atoms, _=pack()
    raw=np.load(OLD/"data/graphs.npz")["raw"]
    model,digest=get_model("B1",2000,"cpu")
    ids=sorted(cfg["indices"]["Validation"],key=lambda i:seed("B1 blind mask",rows[i]["id"]))
    result=[]
    for idx in ids:
        r=rows[idx]
        flat=raw[idx]
        groups=defaultdict(list)
        for slot,(u,v,*t) in enumerate(flat):
            if u>=0:
                groups[int(u),int(v)].append(slot)
        elig=[slots for slots in groups.values() if len(slots)>=3 and flat[:,0].__ge__(0).sum()-len(slots)>=len(slots)]
        if not elig:
            continue
        rng=np.random.default_rng(seed("controlled masks",r["id"]))
        group=elig[rng.integers(len(elig))]
        hold=[i for i,row in enumerate(flat) if row[0]>=0 and i not in group]
        choices=(("single",group[:1]),("multiple",group[:2]),("whole_positive_group",group),
                 ("random_equal_positive",sorted(rng.choice(hold,len(group),replace=False).tolist())))
        noisy=np.repeat(flat[None,:,:],4,axis=0)
        compare=np.repeat(flat[None,:,:],4,axis=0)
        a=torch.tensor(np.repeat(atoms[idx][None,:],4,axis=0),dtype=torch.long)
        ms=np.zeros((4,len(flat)),bool)
        for j,(label,mask) in enumerate(choices):
            ms[j,mask]=True
        noisy[ms]=-2
        x=torch.tensor(noisy,dtype=torch.long)
        lab=torch.tensor(compare,dtype=torch.long)
        with torch.inference_mode():
            h=model(a,x,torch.full((4,),.25))
            logits=model.endpoints(h,a,lab,torch.ones(4,dtype=torch.long))
            p, u=model.initial_heads(h,a)
            u=u.argmax(-1)
            v=model.target_head(h,a,u).argmax(-1)
            gains=[]
            for q in range(3):
                gains.append(model.gain_head(h,u,v,q,gains,torch.ones_like(u)).argmax(-1))
            pred=torch.stack([u,v,*[w-model.spec.bound for w in gains]],dim=-1)
            pred[p.argmax(-1)==0]=-1
            base=torch.ones((4,len(flat)),dtype=torch.long)
            labels=(base,lab[...,0],lab[...,1],*[lab[...,j]+model.spec.bound for j in (2,3,4)])
            nll=sum(-torch.gather(a0.log_softmax(-1),-1,b.clamp_min(0).unsqueeze(-1)).squeeze(-1)
                    for a0,b in zip(logits,labels,strict=True))
            for j,(kind,ix) in enumerate(choices):
                y=set(map(tuple,flat[ix].tolist()))
                yh={tuple(v0) for v0 in pred[j,ix].tolist() if v0[0]>=0}
                result.append(dict(id=r["id"],composition=r["composition"],n=len(r["atoms"]),checkpoint=digest,
                       scope=kind,masked=len(ix),recovered=len(y&yh),predicted=len(yh),nll_sum=float(nll[j,ix].sum()),
                       exact=(yh==y),whole_graph_exact=yh==y,cardinality_error=abs(len(y)-len(yh)),
                       target_pair_count_error="" if kind=="random_equal_positive" else abs(len(ix)-sum(tuple(w[:2])==tuple(flat[ix[0],:2]) for w in yh)),
                       mirror_canonical=True))
        if len(result)==256*4:
            break
    assert len(result)==1024
    write_csv(P185/"P185_Denoising_Diagnostics.csv",result)

if __name__=="__main__":
    import sys
    if sys.argv[1]=="diagnostic":
        diag()
    elif sys.argv[1]=="solver_check":
        print(fit_stats(1000),flush=True)
    else:
        stats=dict(failures=run_failures(),dependence=fit_stats())
        dump(P185/"audit.json",stats)
        print(stats,flush=True)
