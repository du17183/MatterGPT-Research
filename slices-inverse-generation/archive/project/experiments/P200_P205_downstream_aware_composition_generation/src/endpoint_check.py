"""Audit the endpoint record joins and coarse worst-case timeout sensitivity."""
from collections import defaultdict, Counter
from pathlib import Path
from data189 import dump,write_csv,sha
from prepare200 import D,R,read
from stats200 import lines,CONTRASTS,P205

cases=[]
out={}
for tag in ("p200_factorial","p201_response"):
    root=D/tag
    g=read(root/"group_metrics.json")
    e=read(root/"evaluation/work/endpoint_records.json")
    raw=lines(root/"raw.jsonl")
    assert len(e)==len(raw)==1536
    assert {q["row_id"] for q in e}=={q["row_id"] for q in raw}
    rr=defaultdict(Counter)
    failure=defaultdict(int)
    valid_structure=0
    seen=set()
    for q in e:
        a=q["arm"]
        r=q["geometry"]
        rr[a][r["status"]]+=1
        if r["status"]=="TIMEOUT":
            failure[a,q["comp_group"]]+=1
        if r["valid"]:
            if r["structure_sha256"] not in seen:
                assert sha(Path(r["cif"]))==r["cif_sha256"]
                assert sha(Path(r["structure_json"]))==r["structure_sha256"]
                seen.add(r["structure_sha256"])
            valid_structure+=1
    for a,counts in sorted(rr.items()):
        for s,n in sorted(counts.items()):
            cases.append(dict(stage=tag,arm=a,status=s,requests=n))
    out[tag]=dict(requests=len(raw),valid_geometry_records=valid_structure,unique_verified_files=len(seen),
        timeouts=sum(failure.values()),failure_counts={a:dict(v) for a,v in rr.items()})
    if tag=="p200_factorial":
        idx={(x["arm"],x["target"]):x for x in g if x["mode"]=="RAW"}
        ids={x["target"] for x in g}
        vals=[]
        for k,conf in CONTRASTS.items():
            bound=[]
            for target in sorted(ids):
                truth=sum(idx[a,target]["q_rate"]*w for a,w in conf.items())
                lo=truth+sum(failure[a,target]*w/8 for a,w in conf.items() if w<0)
                hi=truth+sum(failure[a,target]*w/8 for a,w in conf.items() if w>0)
                bound.append(dict(estimate=truth,lo=lo,hi=hi))
            vals.append(dict(contrast=k,n=len(bound),**{j:sum(q[j] for q in bound)/len(bound) for j in ("estimate","lo","hi")}))
        write_csv(P205/"P205_Timeout_Sensitivity.csv",vals)
out["P146_Final_accessed"]=False
dump(D/"endpoint_verification.json",out)
write_csv(P205/"P205_Structural_Status_Counts.csv",cases)
print(out,flush=True)
