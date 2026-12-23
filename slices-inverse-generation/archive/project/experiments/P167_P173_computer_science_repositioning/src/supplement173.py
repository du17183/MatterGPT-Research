"""Read-only local graph factorization, statistical scope and hard compute bounds."""
from collections import Counter,defaultdict
from statistics import median
from time import perf_counter
from core173 import *
import numpy as np
from periodic166 import parse,Graph,neg
from codecs153 import C2,TOKENS,WINDOW
from mask30 import Masks,Prefix
import random

def s02():
    _,val=training_rows()
    rows=[]
    peak=0
    for r in val[384:512]:
        seq=[TOKENS[x] for x in r["tokens"]]
        head,atoms,edges,_=parse(seq)
        tagged=[]
        for i,(u,v,t) in enumerate(edges):
            orient=u>v or (u==v and t>neg(t))
            tagged.append(((v,u,neg(t)) if orient else (u,v,t),i,orient))
        canonical=sorted(tagged)
        base=[z[0] for z in canonical]
        count=Counter((u,v) for u,v,t in base)
        order=sorted(enumerate(canonical),key=lambda a:a[1][1])
        latent=[(canon_ix,flip) for canon_ix,(_,_,flip) in order]
        state=Prefix(C2)
        m=Masks(C2)
        decoded=[]
        for j,flip in latent:
            u,v,t=base[j]
            decoded.append((v,u,neg(t)) if flip else (u,v,t))
        assert decoded==edges
        raw=[*head,*atoms,*[q for a,b,t in decoded for q in (str(a),str(b),"".join("-o+"[n+1] for n in t))],"<"]
        assert raw==seq
        for j,t in enumerate(raw):
            assert C2.stoi[t] in m.allowed_ids(state,WINDOW-j)
            state.append(t)
        assert state.phase=="ended"
        g=Graph.from_edges(atoms,edges)
        assert g==Graph.from_edges(atoms,base)
        rows.append(dict(id=r["id"],edge_records=len(edges),distinct_full_label_edges=len(set(base)),
           parallel_endpoint_pairs=sum(n>1 for n in count.values()),self_images=sum(u==v for u,v,t in base),serialized_roundtrip=True))
    table(S/"S02_Two_Level_Labeled_Edge_Replay.csv",rows)
    return {k:sum(r[k] for r in rows) for k in ("serialized_roundtrip","edge_records","parallel_endpoint_pairs","self_images")}

def supplements():
    p=csv_rows(T/"T02_Request_Ownership_Ledger.csv")
    total=sum(float(r["duration"]) for r in p if r["duration"])
    terminal=[r for r in p if r["preserved_status"]=="INVALID_STRUCTURE"]
    bound=sum(float(r["duration"]) for r in terminal)
    arch=read(DATA/"timing.json")
    wall=arch["board"]["end_to_end_s"]
    cand=csv_rows(S/"P170_First_EOS_Paired_Events.csv")
    tmp=defaultdict(list)
    for r in cand:
        y=int(r["new_on_B"]=="True")
        a=float(r["prob_shared"])
        b=float(r["prob_independent"])
        tmp[r["crystal"]].append(((a-y)**2-(b-y)**2,
            float(-np.log(max(1e-12,a if y else 1-a))+np.log(max(1e-12,b if y else 1-b)))))
    arr=np.asarray([np.mean(v,axis=0) for v in tmp.values()])
    rng=np.random.default_rng(1732026)
    ix=rng.integers(len(arr),size=(20000,len(arr)))
    ci=np.quantile(arr[ix].mean(1),[.025,.975],axis=0)
    obs=dict(t02_native_invalid_jobs=len(terminal),t02_native_job_s=bound,
       p96_all_worker_s=total,optimistic_t02_wall_reduction=bound/wall,actual_skips_already_present=960-arch["timed"],
       probability_shared_minus_independent=dict(brier=float(arr[:,0].mean()),brier_ci=ci[:,0].tolist(),
       nll=float(arr[:,1].mean()),nll_ci=ci[:,1].tolist()))
    return obs
if __name__=="__main__":
    assert_cpu()
    part=sys.argv[1]
    out={"s02":s02,"supplements":supplements}[part]()
    gt(part,out)
    print(out,flush=True)
