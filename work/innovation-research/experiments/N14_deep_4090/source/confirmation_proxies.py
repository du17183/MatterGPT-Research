"""Prepare or analyze frozen property proxies for all retained external endpoints."""
from collections import defaultdict
from pathlib import Path
from hashlib import sha256
import csv
import json
import sys

lab=Path(sys.argv[1])
mode=sys.argv[2]
base=lab/"confirmation"
p=base/"proxy"
if mode=="prepare":
    out=p/"evaluation/work"
    out.mkdir(parents=True,exist_ok=False)
    by_sha={}
    link=[]
    for receipt in sorted((base/"p96").glob("*/receipt.json")):
        r=json.loads(receipt.read_text())
        result=r["result"]
        if result["status"]!="UNIQUE_CIF":
            continue
        cif=Path(result["cif"])
        js=cif.with_suffix(".json")
        key=sha256(js.read_bytes()).hexdigest()
        link.append(dict(case=r["case"],arm=r["arm"],structure_sha256=key))
        by_sha.setdefault(key,dict(row_id=r["case"]+"/"+r["arm"],geometry=dict(valid=True,cif=str(cif),
            cif_sha256=sha256(cif.read_bytes()).hexdigest(),structure_json=str(js),structure_sha256=key,native_valid=True)))
    assert link
    (p/"identity.json").write_text(json.dumps(link,indent=2)+"\n")
    (out/"endpoint_records.json").write_text(json.dumps(list(by_sha.values()),indent=2)+"\n")
    print("physical property tasks",len(by_sha),"logical endpoints",len(link),flush=True)
elif mode=="analyze":
    with (p/"evaluation/work/p0/predictions.jsonl").open() as h:
        p0={r["structure_sha256"]:r["P0"] for r in map(json.loads,h)}
    with (p/"evaluation/work/alignn/predictions.jsonl").open() as h:
        prox={r["structure_sha256"]:(r["eform"],r["gap"]) for r in map(json.loads,h)}
    maps=defaultdict(dict)
    for r in json.loads((p/"identity.json").read_text()):
        k=r["structure_sha256"]
        maps[r["case"]][r["arm"]]=(p0[k],*prox[k])
    flat=[]
    for case,arms in maps.items():
        if "b3" not in arms:
            continue
        for arm,pred in arms.items():
            if arm=="b3":
                continue
            b3=arms["b3"]
            diff=[x-y for x,y in zip(pred,b3)]
            flat.append(dict(case=case,arm=arm,p0=pred[0],eform=pred[1],gap=pred[2],
                             p0_delta=diff[0],eform_delta=diff[1],gap_delta=diff[2],
                             property_guard=abs(diff[1])<=.05 and abs(diff[2])<=.15))
    with (base/"Proxy_Paired_Deltas.csv").open("w") as f:
        w=csv.DictWriter(f,list(flat[0]))
        w.writeheader()
        w.writerows(flat)
    print("paired property rows",len(flat),flush=True)
