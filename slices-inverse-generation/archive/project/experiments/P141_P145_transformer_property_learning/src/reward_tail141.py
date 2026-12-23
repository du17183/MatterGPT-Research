"""Use saved endpoint diagnostics only to check T03 reward and geometry side effects."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import numpy as np

from p141core import DATA, ROOT, SUB, csv_rows, read, table

work=DATA/"gpu_discovery"/"evaluation/work"
rows=read(work/"endpoint_records.json")
cache={}
by=defaultdict(list)
for r in rows:
    a=r["policy"]
    if not (a.startswith("T03_") or a in ("DUAL_CENTER","CURRENT_C2")):continue
    g=r["geometry"]
    p=g.get("source_path")
    v={}
    if p and Path(p).exists():
        if p not in cache:cache[p]=read(p)
        v=cache[p].get("diagnostics",{}).get("geometry",{})
    by[a].append(dict(arm=a,id=r["row_id"],valid=g["valid"],status=g["status"],
            suffix_len=r["logical_tokens"]-len(r["prompt"]),receipt_path=p,
            min_dist=v.get("minimum_periodic_distance_A"),volume=v.get("volume_per_atom_A3"),
            lattice_condition=v.get("lattice_condition")))

detail=[]; summary=[]
for a,rs in sorted(by.items()):
    n=len(rs)
    length=np.array([x["suffix_len"] for x in rs])
    row=dict(arm=a,raw=n,valid=sum(x["valid"] for x in rs),less_than_12_suffix_tokens=int((length<12).sum()),
             length_mean=length.mean(),length_P05=float(np.quantile(length,.05)),status_counts=repr(dict(Counter(x["status"] for x in rs))))
    for k in ("min_dist","volume","lattice_condition"):
        vals=np.array([x[k] for x in rs if x[k] is not None])
        row[k+"_known"]=len(vals)
        row[k+"_P05"]=float(np.quantile(vals,.05)) if len(vals) else None
        row[k+"_P95"]=float(np.quantile(vals,.95)) if len(vals) else None
    summary.append(row)
    detail+=rs
table(SUB[144]/"Geometry_Length_Audit.csv",detail)
table(SUB[144]/"Geometry_Length_Summary.csv",summary)
