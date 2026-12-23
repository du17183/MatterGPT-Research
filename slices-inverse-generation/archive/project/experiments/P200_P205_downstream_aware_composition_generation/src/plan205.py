"""Pair-level planning from the frozen P197 pilot. No experimental execution."""
from collections import defaultdict
from math import sqrt
from pathlib import Path
import csv
import numpy as np
from scipy.stats import nct,t
from prepare200 import R,OLD,read
from data189 import dump,write_csv

reports=R/"P205_final_decision"
g=defaultdict(dict)
p=OLD/"data/P197_MatterGPT_Fair_Comparison_pool_stats.json"
for r in read(p):
    if r["task"]=="B" and r["selection"]=="RAW" and r["arm"] in ("D3","AR_C2"):
        g[r["comp_group"]][r["arm"]]=r["qualified_unique"]
assert len(g)==16
dx=np.array([x["D3"]-x["AR_C2"] for x in g.values()])
assert round(dx.mean(),8)==.1328125
sd=float(dx.std(ddof=1))
def pow_(delta,n,scale,alpha):
    nc=sqrt(n)*delta/scale
    z=t.ppf(1-alpha/2,n-1)
    return float(nct.sf(z,n-1,nc)+nct.cdf(-z,n-1,nc))
items=[]
for d in (.03,.05,.08,.1328125):
    for m in (1,1.25):
        for note,alpha in (("single primary",.05),("Holm worst of three",.05/3)):
            fit=next(n for n in range(8,5000) if pow_(d,n,sd*m,alpha)>=.8)
            for n in (32,64,96,128):
                items.append(dict(absolute_effect=d,sigma=sd*m,uncertainty_factor=m,n=n,family=note,
                    alpha=alpha,power=pow_(d,n,sd*m,alpha),n_80pct=fit,
                    requests_2arms_2seeds_K8=2*2*n*8,qualification="planning estimate from one historical seed"))
write_csv(reports/"P205_Confirmation_Power.csv",items)
dump(reports/"P205_Confirmation_Power_Receipt.json",dict(P197_B_n=len(g),P197_delta=float(dx.mean()),
     paired_sd=sd, assumed_indep="target clusters within fixed seed; distinct retraining seeds are not exchangeable with targets",
     method="two-sided noncentral t approximation",scope="Design only"))
print("P197 paired SD",sd,flush=True)
