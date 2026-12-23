"""Audit the resumed stages without changing the earlier delivery or decisions."""
import csv
import json
from collections import Counter
from pathlib import Path
import hashlib
import sys

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "P218_pilot_generation"
HOST = "compute-2"
UUID = "GPU-REDACTED"


def get(path):
    return json.loads(path.read_text())


def rows(path):
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for part in iter(lambda: f.read(1024 * 1024), b""):
            h.update(part)
    return h.hexdigest()


def gpu_scope(scope):
    base = ROOT / "data" / scope
    log = ROOT / "logs" / f"gpu_{scope}.lease.log"
    if not log.is_file():
        return dict(scope=scope, status="NOT_RUN", gpu_h=0.)
    events = {k: float(v) for line in log.read_text().splitlines()
              if line.startswith(("hold_start=", "hold_end=")) for k, v in [line.split("=", 1)]}
    if "hold_start" not in events:
        return dict(scope=scope, status="ADMISSION_BLOCKED", gpu_h=0.)
    if "hold_end" not in events:
        raise RuntimeError(f"Lease not released for {scope}")
    hold = events["hold_end"] - events["hold_start"]
    work = dict(scope=scope, status="GPU_FAILED", hold_seconds=hold, gpu_h=hold / 3600.,
                log_sha256=digest(log), gpu_uuid=UUID, host=HOST)
    receipt = base / "generation_receipt.json"
    if not receipt.is_file():
        return work
    raw = base / "raw.jsonl"
    details = get(receipt)
    assert details["output_sha"] == digest(raw)
    with raw.open() as stream:
        records = [json.loads(line) for line in stream]
    ids = {x["row_id"] for x in records}
    targets = {x["target_id"] for x in records}
    panel = get(ROOT / "manifests/targets.json")[scope]
    expected_n = 15 if scope == "validation" else 12
    if len(ids) != len(records) or targets != {x["id"] for x in panel}:
        raise RuntimeError(f"Request identity mismatch for {scope}")
    assert all(n == expected_n for n in Counter(x["target_id"] for x in records).values())
    calls = Counter()
    for batch in details["execution"]:
        calls.update(batch["calls"])
    work.update(status="GPU_COMPLETE", targets=len(targets), raw_requests=len(records),
                accepted=sum(r["status"] == "ACCEPTED" for r in records),
                raw_terminal=dict(Counter(r["terminal"] for r in records)),
                raw_sha256=digest(raw), elapsed_generate_seconds=details["seconds"],
                decode_seconds=sum(x["wall_s"] for x in details["execution"]),
                cuda_peak_allocated_bytes=details["cuda_peak_allocated_bytes"],
                cuda_peak_reserved_bytes=details["cuda_peak_reserved_bytes"],
                physical_calls=dict(calls),
                device_parity=get(base/"gpu_device_parity.json")["dense_logits_max_error"])
    for name, path in {
        "geometry": base / "evaluation/work/geometry_receipt.json",
        "p0": base / "evaluation/work/p0/receipt.json",
        "alignn": base / "evaluation/work/alignn/receipt.json",
        "metrics": base / "metric_receipt.json",
    }.items():
        if path.is_file():
            work[name] = get(path)
    return work


def main(status):
    scopes = dict((scope, gpu_scope(scope)) for scope in ("validation", "discovery"))
    total = sum(r["gpu_h"] for r in scopes.values())
    assert total <= 2.
    result = dict(status=status, scopes=scopes, total_gpu_h=total,
                  resource_contract_sha256=digest(ROOT/"manifests/p218_compute-2_gpu0_resource_addendum.md"))
    for key, path in {
        "strategy": ROOT / "manifests/strategy_lock.json",
        "discovery_decision": PILOT / "P218_discovery_decision.json",
    }.items():
        if path.is_file():
            result[key] = get(path)
    for key, name in {
        "validation_scores": "P218_Validation_Strategy_Selection.csv",
        "discovery_results": "P218_Pilot_Results.csv",
        "paired_effects": "P218_Equal_Budget_Results.csv",
    }.items():
        p = PILOT / name
        if p.is_file():
            result[key] = rows(p)
    with (PILOT/"P218_compute-2_gpu0_resume_receipt.json").open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")

if __name__ == "__main__":
    main(sys.argv[1])
