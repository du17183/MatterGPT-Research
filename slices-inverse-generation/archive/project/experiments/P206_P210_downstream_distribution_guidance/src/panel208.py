"""Fresh public targets for the independent discovery set."""
import csv, json
import numpy as np
from paths206 import D, P195, P200, R
from data189 import read_rows,sha,stable,dump
old=json.loads((P200/"data/targets.json").read_text())
last=json.loads((P195/"data/generation_panels.json").read_text())
past={q["id"] for v in old.values() for q in v} | {q["id"] for v in last.values() for q in v}
rt=R.parent
paths=(rt/"P180_P184_gauge_feasible_discrete_diffusion/P184_independent_generation/P184_Discovery_Targets.csv",
       rt/"P185_P189_periodic_multiedge_diffusion/data/panel_manifest.csv",
       rt/"P190_P194_node_coverage_constrained_diffusion/data/P190_All_Request_Join.csv")
rows=list(read_rows())
has={q["id"]:q["composition"] for q in rows}
comps={has[k] for k in past}
for f in paths:
    for q in csv.DictReader(f.open()):comps.add(q["composition"])
a=np.load(P195/"data/labels.npz")
y=a["y"]
Y=lambda k: tuple(np.round(y[k],9))
used={Y(i) for i,r in enumerate(rows) if r["composition"] in comps}
v=(y[a["Train"]]-a["loc"])/a["scale"]
table=[]
for j in sorted(a["Calibration"],key=lambda k:stable("P208 discovery",rows[k]["id"])):
    r=rows[j]
    c=r["composition"]
    if c in comps or Y(j) in used:continue
    u=(y[j]-a["loc"])/a["scale"]
    dist=np.linalg.norm(v-u,axis=1)
    n=int((dist<=.25).sum())
    q=dict(id=r["id"],e=float(y[j,0]),b=float(y[j,1]),support={"category":"interpolation" if n>=32 else "boundary" if n>=8 else "sparse"},
           support_neighbors=n,composition_audit_sha=stable("p208 identity",c))
    table.append(q);comps.add(c);used.add(Y(j))
    if len(table)==16:break
assert len(table)==16
dump(D/"p208_targets.json",table)
dump(D/"p208_target_receipt.json",dict(n=len(table),sha=sha(D/"p208_targets.json"),anchor_hashes={str(k):sha(k) for k in paths},
                                      heldout_only_properties=True))
