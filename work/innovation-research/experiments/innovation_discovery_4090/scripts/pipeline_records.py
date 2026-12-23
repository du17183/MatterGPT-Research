"""Map fresh development evidence into the frozen D4 input schema."""
import argparse
import hashlib
import json
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument("experiment",type=Path)
a=p.parse_args()
base=a.experiment/"baselines"
data=json.loads((a.experiment/"datasets/development_queue.local.json").read_text())
roster={r["structure_group"]:r for r in data}
rows=[]
for job in json.loads((base/"generation-b8.json").read_text()):
    draw=job["draw"]
    log=json.loads((base/"p96"/f"draw-{draw}"/"receipt.json").read_text())["result"]
    cif=Path(log["cif"]) if log["cif"] else None
    structure=cif.with_suffix(".json") if cif else None
    source=roster[job["target_id"]]
    tokens=source["raw"].split()
    first_num=next(i for i,w in enumerate(tokens) if w.isascii() and w.isdecimal())
    first_elem=next(i for i,w in enumerate(tokens[:first_num]) if w[0].isupper() and len(w)<=2)
    geometry=dict(valid=log["status"]=="UNIQUE_CIF",cif=str(cif) if cif else None,
                  cif_sha256=log["cif_sha256"],structure_json=str(structure) if structure else None,
                  structure_sha256=hashlib.sha256(structure.read_bytes()).hexdigest() if structure else None,
                  status=log["status"],parsed=bool(cif),native_valid=log["native_pass"],
                  relax_converged=log["diagnostics"].get("relax_converged"),seconds=log["wall_s"])
    rows.append(dict(request_id=job["request_id"],row_id=job["request_id"],target_id=job["target_id"],sampling_seed=4469301,
                    composition=source["composition"],reference_gap=source["gap"],target_system=source["phase"],
                    atom_symbols=tokens[first_elem:first_num],prompt=tokens[:first_num]+["0"],
                    training_seed=9301,draw_index=draw,condition=job["condition"],category="development",
                    geometry=geometry,policy="C2",terminal=job["status"],logical_tokens=job["forward"],completion_s=0.))
(base/"pipeline/evaluation/work/endpoint_records.json").write_text(json.dumps(rows,indent=2)+"\n")
