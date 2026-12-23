"""Paired composition summaries of historical B1 versus continuation."""
from collections import Counter,defaultdict
import csv
import json
from pathlib import Path
import numpy as np

from audit190 import P184,P189,DATA,A,csv_rows
from codec184 import dump,write_csv


def run():
    records=csv_rows(DATA/"P190_All_Request_Join.csv")
    selectors=("B1","B2")
    groups=defaultdict(list)
    detail=[]
    for r in records:
        arm=r["baseline"]
        if arm in selectors:
            groups[arm,r["target"]].append(r)
    panel=sorted({r["target"] for r in records if r["baseline"]=="B1"})
    assert len(panel)==64
    assert all(len(groups[arm,t])==8 for arm in selectors for t in panel)
    res=np.random.default_rng(190194).integers(len(panel),size=(20000,len(panel)))
    for a in selectors:
        batch=[r for p in panel for r in groups[a,p]]
        completed=[r for r in batch if r["partial"]=="False"]
        detail.append(dict(arm=a,n=len(batch),complete_count=len(completed),
                    exhaustion=sum(r["partial"]=="True" for r in batch),
                    proposals_total=sum(int(r["proposals"]) for r in batch),
                    duplicate_rejections_total=sum(int(r["duplicate_rejections"]) for r in batch),
                    duplicate_rejection_prop=sum(int(r["duplicate_rejections"]) for r in batch)/sum(int(r["proposals"]) for r in batch),
                    mean_edges_complete=float(np.mean([int(r["edges"]) for r in completed])),
                    mean_multiedge_bundles_complete=float(np.mean([int(r["multi_pairs"]) for r in completed])),
                    coverage_failed_complete=sum(r["covers_failure"]=="True" for r in completed),
                    unique=sum(r["unique"]=="True" for r in batch),valid=sum(r["reasonable"]=="True" for r in batch)))
    effects=[]
    for metric in ("reasonable","unique","covers_failure","partial"):
        def rate(arm,t):
            return sum(r[metric]=="True" for r in groups[arm,t])/8
        vals=np.array([rate("B2",t)-rate("B1",t) for t in panel])
        low,high=np.quantile(vals[res].mean(1),[.025,.975])
        effects.append(dict(metric=metric,delta_B2_minus_B1=vals.mean(),CI95_low=low,CI95_high=high,targets=64))
    write_csv(A/"P190_Retraining_Endpoint_Degradation.csv",detail)
    write_csv(A/"P190_Retraining_Paired_Effects.csv",effects)


if __name__=="__main__":
    run()
