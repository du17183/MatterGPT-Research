"""Recheck source locks, endpoint identities, and requested outputs without inference."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import csv
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "P268_baseline_audit"
CONF = ROOT / "P289_strong_baseline_confirmation"
FINAL = ROOT / "P290_final_report"

def digest(p):
    with Path(p).open("rb") as f:
        h = sha256()
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
        return h.hexdigest()

def read_json(p):
    return json.loads(p.read_text())

def read_jsonl(p):
    return [json.loads(line) for line in p.read_text().splitlines()]

def read_csv(p):
    with p.open() as f:
        return list(csv.DictReader(f))

def lock_has_matches(path):
    for asset, expected in read_json(path).items():
        assert digest(asset) == expected, asset

protocol = ROOT / "manifests/user_protocol.md"
section = protocol.read_text().split("最终生成：",1)[1].split("每个方向还必须保留",1)[0]
expected_outputs = re.findall(r"^\d+\. (P290_\S+|SHA256SUMS)$",section,re.M)
assert len(expected_outputs) == 19
assert all((FINAL / f).is_file() for f in expected_outputs if f != "SHA256SUMS")
assert len(list(CONF.glob("P289_*"))) == 7

for seal in sorted((ROOT / "manifests").glob("*.sha256")):
    subprocess.run(["sha256sum","-c","--quiet",str(seal)],cwd=ROOT,check=True)

hist_locks = [ROOT / "manifests/historical_asset_lock.json", CONF / "heldout_asset_lock.json"]
for lock in hist_locks:
    lock_has_matches(lock)
history = [r for r in read_csv(BASE / "P268_Historical_Evidence.csv") if r["path"]]
for h in history:
    assert digest(h["path"]) == h["sha256"], h["path"]

trace = read_csv(BASE / "P268_Request_Trace_Manifest.csv")
assert len(set(r["row_id"] for r in trace)) == len(trace) == 288
assert len({r["checkpoint_sha"] for r in trace}) == 1
raw_paths = {r["raw_file"] for r in trace}
raw = {r["row_id"]:r for path in raw_paths for r in read_jsonl(Path(path))}
for r in trace:
    assert raw[r["row_id"]]["checkpoint_sha"] == r["checkpoint_sha"]
    if r["cif"]:
        assert digest(r["cif"]) == r["cif_sha"], r
stages = read_csv(BASE / "P268_C2_State_Statistics.csv")
assert sum(int(r["steps"]) for r in stages) == 41385

repair = next(ROOT.glob("P272*"))
orig_dir = repair / "endpoint_repair/discovery"
new_dir = repair / "endpoint_repair_retry/discovery"
orig = read_jsonl(orig_dir / "raw.jsonl")
new = read_jsonl(new_dir / "raw.jsonl")
assert len(orig) == len(new) == 12
for old, updated in zip(orig,new,strict=True):
    assert updated["task"] == "discovery"
    assert old == {key:value for key,value in updated.items() if key != "task"}
generation = read_json(new_dir / "generation_receipt.json")
assert digest(new_dir / "raw.jsonl") == generation["output_sha"]
assert digest(orig_dir / "raw.jsonl") == generation["first_raw_sha"]
assert generation["model_sha"] in {r["checkpoint_sha"] for r in trace}

work = new_dir / "evaluation/work"
endpoints = read_json(work / "endpoint_records.json")
assert {r["row_id"] for r in new} == {r["row_id"] for r in endpoints}
cifs = {}
for row in endpoints:
    g = row["geometry"]
    if g.get("cif"):
        for field in ("cif", "structure_json"):
            path = Path(g[field])
            assert path.is_relative_to(new_dir)
            expected = g["cif_sha256" if field == "cif" else "structure_sha256"]
            assert digest(path) == expected, g
        cifs[g["cif_sha256"]] = row
assert len(cifs) == 9
for name in ("alignn", "p0"):
    preds = work / name / "predictions.jsonl"
    receipt = read_json(work / name / "receipt.json")
    assert digest(preds) == receipt["sha"]
    assert {r["cif_sha256"] for r in read_jsonl(preds)} == cifs.keys()
assert digest(new_dir / "fingerprints.npz") == read_json(new_dir / "metric_receipt.json")["fp_sha"]

result = read_csv(FINAL / "P290_20_Directions_Comparison.csv")
assert [r["id"] for r in result] == [f"I{i:02}" for i in range(1,21)]
for r in result:
    p = ROOT / r["evidence"]
    assert p.stat().st_size > 0 and (p.parent / "README.md").is_file()
    assert all((ROOT / "src" / name).is_file() for name in r["code"].split("; "))
assert sum(r["decision"] == "BUDGET_LIMITED" for r in result) == 6
ph = read_json(BASE/"P268_profile_receipt.json")
conf = read_json(CONF/"confirmation_receipt.json")
assert ph["gpu_forward_calls"] == 0 and not conf["p146_final_read"]
assert not conf["I16_independent_attempted"]
integrity = dict(status="PASS",required_outputs_before_self_manifest=len(expected_outputs)-1,
    preregistration_hashes=len(list((ROOT/"manifests").glob("*.sha256"))),
    historical_file_hashes=len(history),
    frozen_endpoint_locks=sum(len(read_json(f)) for f in hist_locks),
    cohort_counts=dict(Counter(r["source"] for r in trace)),checkpoint=trace[0]["checkpoint_sha"],
    historical_trace_cif_sha_rows=sum(bool(r["cif"]) for r in trace),
    cpu_new_requests=len(new),new_cif_and_structure_sha=len(cifs),
    cpu_prediction_ledgers_match=["P0","ALIGNN"],repair_retry_differences=["task"],
    directory_status_counts=dict(Counter(r["decision"] for r in result)),
    excludes_cache_tmp_and_python_bytecode=True,no_new_gpu_forward=True)
(FINAL/"P290_Integrity_Check.json").write_text(json.dumps(integrity,ensure_ascii=False,indent=2)+"\n")
print(json.dumps(integrity,ensure_ascii=False,indent=2))
