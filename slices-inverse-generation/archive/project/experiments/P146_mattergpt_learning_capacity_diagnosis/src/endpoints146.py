"""Preserve every request, every selected slot, and evaluator comparisons without new predictions."""
from collections import defaultdict
from itertools import combinations
from pathlib import Path
import math
import sys
import numpy as np
from scipy.stats import pearsonr,spearmanr

from p146 import *
from select111 import take

def comparison(r):
    z=[a for a in r if a["valid"] and a["P0"] is not None and a["eform"] is not None]
    if not z:
        return dict(evaluated=0)
    da=np.array([r["eform"] for r in z]);db=np.array([r["P0"] for r in z]);t=np.array([r["target"] for r in z])
    a,b=abs(da-t)<=.35,abs(db-t)<=.35
    dc=da-db
    return dict(evaluated=len(z),cross_proxy_MAE=float(abs(dc).mean()),cross_proxy_bias=float(dc.mean()),
                cross_pearson=float(pearsonr(da,db).statistic) if len(z)>2 and np.ptp(da)*np.ptp(db)>0 else None,
                cross_spearman=float(spearmanr(da,db).statistic) if len(z)>2 and np.ptp(da)*np.ptp(db)>0 else None,
                same_point_energy_hit_agreement=float((a==b).mean()),ALIGNN_hit_evaluated=float(a.mean()),P0_hit_evaluated=float(b.mean()),
                ALIGNN_hit_all=float(a.sum()/len(r)),P0_hit_all=float(b.sum()/len(r)))

def main(stage):
    q=DATA/stage
    p=read(q/"pools.json")
    raw={r["record_id"]:r for r in read(q/"generated.json")}
    keep=[]; selections=[];groups=defaultdict(list)
    assert sum(len(x["rows"]) for x in p)==len(raw)
    for r in p:
        rs=r["rows"]
        for idx,z in enumerate(rs):
            old=raw[z["id"]]
            keep.append(z|dict(request_id=old["request_id"],tape_sha=old["tape_sha256"],model_sha=old["checkpoint_sha256"],
                               exact_tokens=len(old["token_ids"]) if old["first_eos"] is None else old["first_eos"]+1,
                               reconstruction_seed=old["reconstruction_seed"]))
        groups[r["policy"],"RAW"]+=rs
        for method in ("D2","D4"):
            ids,trace=take(rs,r["distance"],method,3,r["seed"],r["target_id"])
            for j,(idx,tr) in enumerate(zip(ids,trace,strict=True)):
                item=rs[idx]
                selections.append(dict(policy=r["policy"],target_id=r["target_id"],seed=r["seed"],rank=j+1,method=method,draw=item["draw"],
                  selected_row=item["id"],status=item["geometry_status"],valid=item["valid"],joint=item["joint"],P0=item["P0"],ALIGNN_energy=item["eform"],
                  ALIGNN_gap=item["gap"],cluster=item.get("cluster"),E3=item["e3"],reason=tr["reason"],selection_score=tr["selection_score"]))
                groups[r["policy"],method].append(item)
    table(q/"all_endpoint_failure_and_identity.csv",keep)
    table(q/"selected_slots_with_fallback.csv",selections)
    cross=[]
    for (name,sel),zz in sorted(groups.items()):
        cross.append(dict(cohort=stage,model=name,selection=sel,slots=len(zz),**comparison(zz)))
    table(SEC["G"]/f"new_{stage}_evaluator_comparison.csv",cross)
    print(stage,len(keep),len(selections),flush=True)

if __name__=="__main__":main(sys.argv[1])
