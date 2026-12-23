"""Geometry audit using only archived GFN-FF target distances as input."""
import gzip
from collections import defaultdict
import time
import numpy as np
from scipy.linalg import eigvalsh

from geometry123 import descriptor, spd_distance
from edges123 import ROOT,DXL,I01,emit,jsonl,native_unique,save

SIX=DXL/"experiments/20261121_compute-1_sli2cry_p6/profiling/solver_inputs.jsonl.gz"

def run():
    start=time.perf_counter()
    raw={s["id"]:s for s in jsonl(ROOT/"data/i01_index.jsonl")}
    i01={s["id"]:s for s in jsonl(I01/"data/aligned.jsonl")}
    from json import loads
    gauge=loads((ROOT/"data/native_tree_gauges.json").read_text())
    with gzip.open(SIX,"rt") as stream:old=[loads(l) for l in stream]
    all_=[]
    for r in old:
        rid=r["id"]
        if not rid in i01:
            all_.append(dict(id=rid,status="NO_REGISTERED_CIF"));continue
        i=i01[rid];ctx=r["input"]
        e=[]
        for u,v,t in raw[rid]["raw_edges"]:e.append((u,v,tuple(t)))
        e=native_unique(e)
        target=np.diag(np.array(ctx["kwargs"]["args"][2],float))
        assert len(target)==len(e)
        d=np.asarray(i["F0"])-np.asarray(gauge[rid])
        h=np.asarray(i["H0"]);hy=np.asarray(i["HY"])
        source=np.asarray([s["abc"] for s in ctx["stage1"]["sites"]])
        archived=np.asarray(ctx["stage1"]["lattice"]["matrix"])
        assert abs(source-np.asarray(i["F0"])).max()<1e-10
        assert abs(archived@archived.T-h@h.T).max()<1e-8
        matrix=descriptor(np.asarray([d[v]-d[u]+np.asarray(t) for u,v,t in e]))
        indices=defaultdict(list)
        for j,(u,v,_) in enumerate(e):indices[(u,v)].append(j)
        parts=list(indices.values());a=[p[0] for p in parts]
        views={"B2_representative":(matrix[a],target[a]),"B3_mean_equation":
          (np.array([matrix[b].mean(0) for b in parts]),np.array([target[b].mean() for b in parts])),
          "B4_all":(matrix,target)}
        g0=h@h.T;g=np.array([g0[0,0],g0[1,1],g0[2,2],g0[0,1],g0[0,2],g0[1,2]])
        row=dict(id=rid,status="OK",fold=i["fold"],orig=spd_distance(h,hy),stage2=spd_distance(np.asarray(i["H1"]),hy))
        for name,(a,b) in views.items():
            delta=np.linalg.lstsq(a,b-a@g,rcond=1e-8)[0]
            x,y,z,a_,b_,c_=g+delta
            gg=np.array([[x,a_,b_],[a_,y,c_],[b_,c_,z]])
            ev=eigvalsh(gg)
            ok=bool(ev.min()>1e-8 and ev.max()/ev.min()<=1e4)
            q=np.linalg.cholesky(gg) if ok else h
            row[name]=spd_distance(q,hy)
            row[name+"_fallback"]=not ok
        all_.append(row)
    emit(ROOT/"data/GFN_archived_diagnostic.csv",all_)
    result={}
    for name in ("all","test"):
        pool=[r for r in all_ if r["status"]=="OK" and (name=="all" or r["fold"]==name)]
        variants=("orig","stage2","B2_representative","B3_mean_equation","B4_all")
        result[name]=dict(n=len(pool),median={x:float(np.median([r[x] for r in pool])) for x in variants},
                          fallback={x:sum(r.get(x+"_fallback",False) for r in pool) for x in variants},
                          B4_beats_native_init=sum(r["B4_all"]<r["orig"] for r in pool),
                          B4_beats_B3=sum(r["B4_all"]<r["B3_mean_equation"] for r in pool))
    save(ROOT/"data/GFN_archived_diagnostic.json",dict(n_raw=len(old),split=result,wall_s=time.perf_counter()-start,gpu_h=0))
if __name__=="__main__":run()
