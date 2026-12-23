"""Summarize the fixed negative GCO result without changing release metrics."""
from collections import defaultdict
import csv
from pathlib import Path
import math
import statistics as st

ROOT=Path(__file__).resolve().parents[1]
A=ROOT/"P253_gradient_conflict_diagnosis"

def load(p):
    with p.open() as f:
        return list(csv.DictReader(f))

def write(p,rs):
    with p.open("x",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rs[0]))
        w.writeheader()
        w.writerows(rs)

def main():
    raw=load(A/"P253_Layerwise_Conflict.csv")
    phase=load(A/"P253_Token_Phase_Conflict.csv")
    stores=defaultdict(list)
    cols={}
    for r in raw:
        stores[("layer",r["block"],r["task"])].append(r)
        if r["task"]!="E_vs_B":
            continue
        stores[("region",r["region"]+"/"+r["gap"],r["block"])].append(r)
    for r in phase:
        stores[("semantic",r["semantic_phase"],r["block"])].append(r)
    result=[]
    for keys,rr in sorted(stores.items()):
        v=[float(r["cos"]) for r in rr if r["cos"]]
        ratios=[float(r["norm_ratio"]) for r in rr if r["norm_ratio"]]
        result.append(dict(scope=keys[0],name=keys[1],group=keys[2],rows=len(rr),finite=len(v),
             mean_cos=st.mean(v) if v else None,min_cos=min(v) if v else None,max_cos=max(v) if v else None,
             n_below_minus_005=sum(z<-.05 for z in v),n_above_005=sum(z>.05 for z in v),
             n_neutral=sum(abs(z)<=.05 for z in v),median_norm_ratio=st.median(ratios) if ratios else None))
    write(A/"P253_Grouped_Gradient_Summary.csv",result)
    k=lambda r:(r["seed"],r["step"],r["batch"],r["block"])
    by=defaultdict(dict)
    for r in raw:
        if r["task"] in ("E_vs_EB","B_vs_EB","E_vs_B"):
            by[k(r)][r["task"]]=r
    centered=[]
    for (seed,step,mb,module),tri in sorted(by.items()):
        a,b,c=(tri[x] for x in ("E_vs_B","E_vs_EB","B_vs_EB"))
        if any(not x["cos"] for x in (a,b,c)):
            continue
        e,bb=map(float,(a["g1_norm"],a["g2_norm"]))
        eb=float(b["g2_norm"])
        eb_dot=e*bb*float(a["cos"])
        e_j=e*eb*float(b["cos"])
        b_j=bb*eb*float(c["cos"])
        ep=max(0.,(e*e+eb*eb-2*e_j))
        bp=max(0.,(bb*bb+eb*eb-2*b_j))
        if ep*bp<1e-12:
            continue
        rho=(eb_dot-e_j-b_j+eb*eb)/math.sqrt(ep*bp)
        centered.append(dict(seed=seed,step=step,minibatch=mb,block=module,centered_cos=max(-1.,min(1.,rho)),
           residual_norm_E=math.sqrt(ep),residual_norm_B=math.sqrt(bp),scope="EXPLORATORY; not independent objective gradients"))
    write(A/"P253_Exploratory_Centered_Gradients.csv",centered)
    print("P253 layers and phases",len(result),"exploratory centered",len(centered))
if __name__=="__main__":
    main()
