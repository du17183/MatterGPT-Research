"""Bridge confirmed geometry outputs to the frozen P0 and ALIGNN evaluators."""
from collections import defaultdict
from hashlib import sha256
import json
import sys
from pathlib import Path

e=Path(sys.argv[1])
base=e/"confirmation"
rows=[]
links=[]
seen={}
for p in sorted((base/"p96").glob("*/receipt.json")):
    receipt=json.loads(p.read_text())
    if receipt.get("arm") not in ("b3","trf_jac","guarded","periodic","broyden"):
        continue
    result=receipt["result"]
    cif=result["cif"]
    if result["status"]!="UNIQUE_CIF" or not cif:
        continue
    cif=Path(cif)
    structure=cif.with_suffix(".json")
    identity=sha256(structure.read_bytes()).hexdigest()
    links.append(dict(case=receipt["case"],arm=receipt["arm"],structure_sha256=identity))
    if identity in seen:
        continue
    seen[identity]=True
    rows.append(dict(row_id=f"{receipt['case']}/{receipt['arm']}",
        geometry=dict(valid=True,cif=str(cif),cif_sha256=sha256(cif.read_bytes()).hexdigest(),
             structure_json=str(structure),structure_sha256=identity,native_valid=True,parsed=True)))
out=base/"proxy"
d=out/"evaluation/work"
d.mkdir(parents=True,exist_ok=False)
(d/"endpoint_records.json").write_text(json.dumps(rows,indent=2)+"\n")
(out/"pair_identity.json").write_text(json.dumps(links,indent=2)+"\n")
print(len(rows),"unique exact structures; logical arms",len(links))
