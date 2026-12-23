"""Verify frozen source bytes and characterize physical/risk evidence without new inference."""
from collections import Counter
from pathlib import Path
import csv
import sys
import math
import os

import numpy as np

from shared import DATA, DIRS, EXP, ROOT, arm, csv_read, csv_write, dump, read, sha


def physical_scope():
    csv.field_size_limit(sys.maxsize)
    paths = {
        "P95 native/replay": next(EXP.glob("P95_*")) / "reports/P95_reconstruction_replay_results.csv",
        "P96 backend": next(EXP.glob("P96_*")) / "reports/P96_backend_regression.csv",
        "P117 MatterSim": DIRS[117] / "P117_Relaxation_Results.csv",
        "P117 QE technical": DIRS[117] / "P117_DFT_Results.csv",
        "P119 thesis map": DIRS[119] / "P119_Claim_Evidence_Matrix.md",
    }
    output = []
    for key, path in paths.items():
        rows = csv_read(path) if path.suffix == ".csv" else []
        scope = {"P95 native/replay": "Stage reconstruction replay/diagnostics, no common independent relaxation pair protocol",
                 "P96 backend": "Repair and backend regressions, no independent common physical pair protocol",
                 "P117 MatterSim": "40 selected endpoints; common protocol, not K8 all candidates",
                 "P117 QE technical": "DFT technical L0 cases and guarded aborts; no complete L2 pair",
                 "P119 thesis map": "Consolidates existing claims without new physical labels"}[key]
        output.append(dict(dataset=key,path=str(path),sha256=sha(path),rows=len(rows) if rows else None,
                           status_counts=dict(Counter(r.get("status") for r in rows)),admission=scope))
    csv_write(DATA / "physical_archive_scope.csv", output)
    risk = csv_read(arm(403) / "heldout_risk_scores.csv")
    table = []
    for method in ("base", "two_feature"):
        ordered = sorted(risk, key=lambda r: (-float(r[method]), r["id"]))
        for retained in (10, 20, 30, 40):
            good = sum(r["converged"] == "True" for r in ordered[:retained])
            table.append(dict(model=method, retained=retained, eligible=len(risk),
                              converged=good, failure_fraction=1 - good / retained))
    csv_write(arm(403) / "risk_coverage_descriptive.csv", table)
    pairs = csv_read(arm(404) / "physical_same_composition_pairs.csv")
    good = [r for r in pairs if r["paired_converged"] == "True"]
    delta = np.array([float(r["D4_minus_D2_Eafter"]) for r in good])
    by = {"mean_Eafter": float(delta.mean()), "min_Eafter": float(delta.min()), "max_Eafter": float(delta.max()),
          "D2_converged": sum(r["D2_status"] == "CONVERGED" for r in pairs),
          "D4_converged": sum(r["D4_status"] == "CONVERGED" for r in pairs),
          "jointly_converged": len(good), "relaxed_pairs_matched": sum(r["matched_after"] == "True" for r in good)}
    dump(DATA / "physical_pairs_summary.json", by)


def freeze():
    sources = read(DATA / "pool_sources.json")
    check = {}
    for r in sources["inputs"]:
        if r.get("pool_sha"):
            check[r["path"]] = r["pool_sha"]
            check[r["raw"]] = r["raw_sha"]
    for r in csv_read(DATA / "history_overlap.csv"):
        check[r["path"]] = r["sha256"]
    p117 = DIRS[117] / "P117_Relaxation_Results.csv"
    check[str(p117)] = read(DATA / "physical_audit.json")["p117_sha"]
    lk = read(DIRS[116] / "manifests/experiment_lock.json")
    check[str(DIRS[116] / lk["panels"]["test"]["request_path"])] = lk["panels"]["test"]["request_sha"]
    check[str(next(EXP.glob("P30_*")) / "src/mask30.py")] = lk["config"]["service"]["c2_source_sha256"]
    for x in lk["models"]:
        for field in ("path", "checkpoint", "file"):
            if field in x:
                p = Path(x[field])
                if not p.is_absolute():
                    p = EXP.parent / p
                assert p.is_file(), p
                check[str(p)] = x["sha256"]
                break
    rows = [dict(path=p, expected=v, observed=sha(Path(p))) for p,v in sorted(check.items())]
    csv_write(ROOT / "manifests/historical_SHA_verification.csv", rows)
    assert all(r["expected"] == r["observed"] for r in rows)
    print("frozen hash checks", len(rows), flush=True)


if __name__ == "__main__":
    physical_scope()
    freeze()
