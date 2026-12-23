"""Analyze property-proxy repeatability on the matched external endpoints."""
from collections import defaultdict
from pathlib import Path
import csv
import json
import sys
import numpy as np

exp=Path(sys.argv[1])
base=exp/"confirmation/proxy"
links=json.loads((base/"pair_identity.json").read_text())
def rows(name):
    with (base/"evaluation/work"/name/"predictions.jsonl").open() as f:
        return {r["structure_sha256"]:r for r in map(json.loads,f)}
p0=rows("p0")
alignn=rows("alignn")
by=defaultdict(dict)
for r in links:
    sha=r["structure_sha256"]
    prediction=alignn[sha]
    by[r["case"]][r["arm"]]=[p0[sha]["P0"],prediction["eform"],prediction["gap"]]
records=[]
for name,arms in by.items():
    if "b3" not in arms:
        continue
    base=np.asarray(arms["b3"])
    for arm in ("trf_jac","guarded","periodic","broyden"):
        if arm not in arms:
            continue
        vals=np.asarray(arms[arm])
        diff=vals-base
        records.append(dict(case=name,arm=arm,
            **{f"diff_{label}":float(d) for label,d in zip(("P0_eV_per_atom","ALIGNN_eform_eV_per_atom","ALIGNN_gap_eV"),diff)}))
print(f"Comparable pair endpoints and arms: {len(records)}")
with (exp/"confirmation/External_Proxy_Pairs.csv").open("w") as f:
    writer=csv.DictWriter(f,list(records[0]))
    writer.writeheader()
    writer.writerows(records)
