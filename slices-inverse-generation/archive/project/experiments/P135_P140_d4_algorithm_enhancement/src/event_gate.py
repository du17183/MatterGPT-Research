"""Historical causal event discrimination at fixed committed-edge counts."""
from collections import Counter,defaultdict
from itertools import combinations
from time import perf_counter

import numpy as np

from shared import DATA,arm,dump,load_gzip,csv_write
from static import immutable_discovery
from views import graph,motifs


def feature(z,e):
    return motifs(z,e)


def rec_tokens(z,edge):
    k=Counter(z)
    for u,v,t in edge:
        k.update((str(u),str(v),"".join("+" if i>0 else "-" if i<0 else "o" for i in t)))
    return k


def containment(a,b):
    return sum((a&b).values())/max(1,sum(a.values()))


def endpoint_eval(data):
    z=np.array([[r["event"],r["token"]] for r in data])
    y=np.array([r["duplicate"] for r in data],int)
    groups=sorted({r["target_group"] for r in data})
    ords=np.array([groups.index(r["target_group"]) for r in data])
    source=[np.argsort(-z[:,j],kind="stable") for j in (0,1)]
    splits=[np.r_[True,np.diff(z[o,j])<0] for j,o in enumerate(source)]
    def ap(w):
        res=[]
        for order,seg in zip(source,splits,strict=True):
            ww=w[order]
            yy=y[order]*ww
            ends=np.r_[np.flatnonzero(seg)[1:]-1,len(order)-1]
            P=np.cumsum(yy)[ends]
            W=np.cumsum(ww)[ends]
            py=np.diff(np.r_[0,P])
            res.append(float((py*P/W.clip(1)).sum()/max(1,P[-1])))
        return res
    v=ap(np.ones(len(y),int))
    positive={data[i]["target_group"] for i in np.flatnonzero(y)}
    rng=np.random.default_rng(13543)
    replicated=[]
    for k in range(1000):
        weight=np.bincount(rng.integers(len(groups),size=len(groups)),minlength=len(groups))[ords]
        a,b=ap(weight)
        replicated.append(a-b)
    return dict(AUPRC_event=v[0],AUPRC_token=v[1],effect=v[0]-v[1],CI95=np.quantile(replicated,[.025,.975]).tolist(),
          n=len(data),positive=int(y.sum()),positive_target_groups=len(positive),all_groups=len(groups))


def main():
    start=perf_counter()
    pools=immutable_discovery(load_gzip(DATA/"authenticated_pools.jsonl.gz"))
    trial=[]
    for p in pools:
        rows=p["rows"]
        history=[]
        for i,r in enumerate(rows):
            z,e=graph(r["slices"])
            if not (z and e and r["valid"] and r["e3"] is not None):continue
            for n in (1,4,8,16,24):
                if len(e)<n:continue
                a=feature(z,e[:n])
                b=rec_tokens(z,e[:n])
                assert a==feature(z,tuple(e[:n])+tuple(e[:0])) # future edges do not enter the call
                for j,zref,eref,gold,m,t in history:
                    if len(eref)<n:continue
                    trial.append(dict(pool=p["pool_id"],target_group=p["comp_key"],i=i,j=j,edges=n,event=containment(a,m),
                         token=containment(b,t),duplicate=r["e3"]==gold,arm="frozen_history"))
            history.append((i,z,e,r["e3"],feature(z,e),rec_tokens(z,e)))
    vv={n:endpoint_eval([r for r in trial if r["edges"]==n]) for n in (1,4,8,16,24)}
    lock=vv[8]
    ready=(lock["positive"]>=80 and lock["positive_target_groups"]>=20 and
           lock["effect"]>=.03 and lock["CI95"][0]>0)
    csv_write(arm(407)/"causal_pair_scores.csv",trial)
    dump(arm(407)/"causal_gate.json",dict(passed=bool(ready),checkpoint_protocol="P116 MLE C2 K=8",
          stored_targets=len(pools)//3,statistics=vv,main_edge_count=8,wall_s=perf_counter()-start))
    print("D407",ready,lock,flush=True)


if __name__=="__main__":
    main()
