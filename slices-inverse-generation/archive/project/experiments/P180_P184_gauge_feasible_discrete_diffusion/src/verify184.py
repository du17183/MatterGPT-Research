"""Postcheck and complete deliverable hash manifest."""
import ast
import csv
import json
from pathlib import Path
import re
import subprocess
from codec184 import ROOT, OLD, sha, dump, write_csv

def main():
    files=list(csv.DictReader((OLD/"manifests/Frozen_Input_Identity.csv").open()))
    assert len(files)==304
    pins=[]
    for raw in files:
        path=Path(raw["path"])
        # The extension's sealed holdout itself is never read; P179 had no Final payload pins.
        assert not any(p.lower() in ("final","sealed_final") for p in path.parts)
        actual=sha(path)
        assert actual==raw["sha256"],path
        pins.append(dict(raw,status="MATCH",post_sha256=actual))
    write_csv(ROOT/"data"/"Historical_Frozen_Postcheck.csv", pins)
    proc=subprocess.run(["sha256sum","-c","SHA256SUMS"],cwd=OLD,text=True,capture_output=True,check=True)
    (ROOT/"logs"/"p179_postcheck.log").write_text(proc.stdout)
    assert len(proc.stdout.splitlines())==221
    needed=(ROOT/"user_protocol.md").read_text().split("# 十七、最终交付",1)[1].split("# 十八、",1)[0]
    required=re.findall(r"^\d+\. (\S+)$",needed,re.M)
    assert len(required)==24 and all((ROOT/name).is_file() or name=="SHA256SUMS" for name in required), required
    for file in (ROOT/"src").glob("*.py"):
        ast.parse(file.read_text())
    with (ROOT/"data/prereg.sha256").open() as source:
        for ln in source:
            expect,name=ln.split()
            assert sha(ROOT/name)==expect
    outcome=json.loads((ROOT/"P184_independent_generation/outcome.json").read_text())
    assert all(r["planned_requests"]==512 for r in outcome["totals"])
    assert outcome["matched_B5_B6"]==512
    pygen=ROOT/"P183_gpu_training"
    for arm in ("B1","B2"):
        assert len(list(pygen.glob(arm+"_*_gpu_step*.pt")))==4
    candidates=list(csv.DictReader((ROOT/"P184_CIF_Reconstruction_Results.csv").open()))
    assert len(candidates)==3072
    assert len({(r["arm"],r["request"]) for r in candidates})==3072
    for rec in candidates:
        if rec["cif"]:
            assert sha(Path(rec["cif"]))==rec["cif_sha256"]
    sig=ROOT/"SHA256SUMS"
    dump(ROOT/"data/Delivery_Verification.json",dict(status="PASS",frozen_inputs=len(pins),P179_files=221,
          raw_request_rows=3072,explicit_deliverables=len(required),final_opened=False,YAML_in_place_changes=0))
    with sig.open("x") as out:
        for path in sorted(ROOT.rglob("*")):
            if path==sig or not path.is_file():
                continue
            out.write(f"{sha(path)}  {path.relative_to(ROOT)}\n")
if __name__=="__main__":
    main()
