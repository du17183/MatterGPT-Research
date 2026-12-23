"""Check that teacher output compositions do not expose the new target structures."""
import csv
from pathlib import Path
import json
from pymatgen.core import Structure
from common256 import composition, key, P225

root=Path(__file__).resolve().parents[1]
k=root/"P259_best_of_k_teacher_distillation"
sets=json.loads((k/"teacher_candidates_with_probs.json").read_text())
targets=json.loads((k/"P259_new_targets.json").read_text())
path=P225/"P225_shared_audit/Discovery_manifest.csv"
with path.open() as f:
    historical={r["material_id"]:r["reduced_composition_identity"] for r in csv.DictReader(f)}
values={t["id"]:historical[t["id"]] for t in targets}
assert all(values[t["id"]]==t["comp"] for t in targets)
assets=[(r["stable_id"],key(composition([site.specie.symbol for site in Structure.from_file(r["cif"])])))
        for pool in sets for r in pool["items"]]
ov=[(sid,i) for sid,comp in assets for i,x in values.items() if comp==x]
proof=dict(teacher_comp_count=len(set(v for _,v in assets)),target_count=len(values),overlap=ov)
with (k/"P259_Actual_Teacher_Composition_Audit.json").open("x") as f:
    json.dump(proof,f,indent=2)
    f.write("\n")
print(proof,flush=True)
