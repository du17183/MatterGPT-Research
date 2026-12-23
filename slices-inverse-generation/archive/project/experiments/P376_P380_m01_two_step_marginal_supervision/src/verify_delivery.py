"""Verify deliverables, the locked historical files, and no fabricated downstream scores."""
import ast
import csv
import hashlib
import json
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()


def csv_rows(relative):
    with (ROOT/relative).open(newline="") as f:
        return list(csv.DictReader(f))


def main():
    req=set(re.findall(r"\bP380_[A-Za-z0-9_]+\.(?:md|csv)\b",(ROOT/"manifests/user_protocol.md").read_text()))
    assert len(req)==27 and all((ROOT/f).is_file() for f in req),req
    for p in (ROOT/"src").glob("*.py"):
        ast.parse(p.read_text())
    for receipt in (ROOT/"manifests").glob("*.sha256"):
        for line in receipt.read_text().splitlines():
            expected,path=line.split(maxsplit=1)
            assert sha(ROOT/path)==expected, path
    lock=json.loads((ROOT/"manifests/execution_lock.json").read_text())
    for path,expected in list(lock["source_hashes"].items())+[(lock["teacher_path"],lock["teacher_sha256"]),
            (lock["student_base_path"],lock["student_base_sha256"])]:
        assert sha(Path(path))==expected,path
    coverage=csv_rows("P380_C2_State_Coverage.csv")
    assert len(coverage)==7 and sum(int(r["count"]) for r in coverage)==560 and sum(int(r["adaptive_cap_fail"]) for r in coverage)==6
    assert [r["phase"] for r in coverage if r["gold_gate"]=="FAIL"]==["header"]
    assert all(r["status"]=="NOT_RUN" for r in csv_rows("P380_Training_Results.csv"))
    for f in ("P380_C0_Generation_Results.csv","P380_C2_Generation_Results.csv","P380_RAW_Quality_Results.csv"):
        assert all(r["status"]=="NOT_RUN" and r["actual_requests"]=="0" for r in csv_rows(f))
    supplemental=json.loads((ROOT/"P376_stratified_probability_validation/P86_dev_replay_receipt.json").read_text())
    assert supplemental["audited"]==14 and not supplemental["cuda_initialized"]
    for path,expected in supplemental["source_paths"].items():
        assert sha(Path(path))==expected,path
    assert "OK" in (ROOT/"logs/objective_unit_tests.log").read_text()
    raw=json.loads((ROOT/"logs/array_independent_replay.log").read_text().splitlines()[-1])
    assert raw["prefixes"]==560 and raw["branches"]==21224 and raw["status"]=="PASS"
    for path in ROOT.rglob("P3*.md"):
        for link in re.findall(r"\[[^\]]+\]\(([^)]+)\)",path.read_text()):
            if link.startswith(("https://","http://","#")):
                continue
            target=path.parent/re.sub(r":\d+$","",link)
            if target.name=="SHA256SUMS":
                continue
            assert target.exists(),(path,link)
    print(f"PASS: {len(req)} P380 named files, historical lock rechecked, 560 distributions, 21,224 branch receipts, 14 supplemental dev states and gated NOT_RUN")


if __name__=="__main__":
    main()
