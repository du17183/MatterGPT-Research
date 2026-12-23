"""After an original timeout, fill missing valid CPU singlepoints in new evidence."""
import os
from collections import Counter

from physical124 import ROOT, MODEL, PANEL, assess, journal, torch, NequIPCalculator, sha_file, save
import json
import time

def main():
    resources=(ROOT/"logs/physical.resources.txt").read_text()
    assert "Exit status: 124" in resources, "original run must have hit its hard deadline"
    assert not (ROOT/"data/physical_receipt.json").is_file()
    start=time.perf_counter()
    previous_file=ROOT/"data/model_singlepoints.jsonl"
    previous=journal(previous_file)
    fingerprint=sha_file(previous_file)
    existing={(r["id"],r["arm"]) for r in previous}
    rows=[]
    torch.set_num_threads(1)
    model_sha=sha_file(MODEL)
    calc=NequIPCalculator.from_compiled_model(str(MODEL),device="cpu",chemical_species_to_atom_type_map=True)
    with (ROOT/"data/model_singlepoints_completion.jsonl").open("x") as fo:
        for row in journal(ROOT/"data/48_mechanism_records.jsonl.gz"):
            if row["arm"] not in PANEL or (row["id"],row["arm"]) in existing:continue
            if row["arm"]=="B3_full_wrong_chart" and not row["geometry_pass"]:
                result=dict(id=row["id"],arm=row["arm"],fold=row["fold"],status="B3_GEOMETRY_GUARD_AFTER_TIMEOUT",wall_s=0.)
            else:result=assess(calc,row)
            rows.append(result)
            fo.write(json.dumps(result,allow_nan=False)+"\n");fo.flush()
    assert sha_file(previous_file)==fingerprint and sha_file(MODEL)==model_sha
    assert len(rows)+len(previous)==240
    save(ROOT/"data/physical_completion_receipt.json",dict(n=len(rows)+len(previous),old_n=len(previous),completion_n=len(rows),
        statuses=dict(Counter(x["status"] for x in (previous+rows))),device="cpu",weight_sha256=model_sha,torch=torch.__version__,
        model=str(MODEL),old_jsonl_sha256=fingerprint,wall_s=time.perf_counter()-start,gpu_h=0,kind="CPU singlepoint completion after time budget; unsafe wrong-chart missing rows skipped"))
if __name__=="__main__":main()
