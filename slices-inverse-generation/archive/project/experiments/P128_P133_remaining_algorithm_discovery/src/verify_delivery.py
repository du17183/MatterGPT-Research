"""Validate coverage, per-arm receipts, and the immutable Final holdout boundary."""
import csv
import hashlib
import json
from pathlib import Path
import sys

HOME=Path(__file__).resolve().parents[1]
FILES=("Historical_Audit.md","Literature_Review.md","Algorithm_Design.md","Experiment_Protocol.md",
       "Implementation.md","Training_Curves.csv","Pilot_Results.md","Ablation_Results.md",
       "Compute_Cost.md","GO_STOP_Decision.md","SHA256SUMS")


def rows(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def main():
    data=HOME/"data"
    seal=rows(data/"sealed_final_panel.csv")
    labels={r["cif_sha"] for r in seal}
    hashes={r["raw_sha"] for r in seal}
    uids={r["id"] for r in seal}
    assert len(seal)==288 and len(hashes)==288
    summ=rows(HOME/"P134_Algorithm_Comparison.csv")
    ids={f"I{i:02}" for i in range(1,21)}
    assert len(summ)==20 and {r["id"] for r in summ}==ids
    for name in sorted(ids)[4:]:
        p=HOME/name
        assert all((p/f).is_file() for f in FILES), name
        z=json.loads((p/"result.json").read_text())
        assert z["direction"]==name and z["status"] in ("STOP","CONDITIONAL GO","GO")
        c=list(p.glob("*/cost.json"))
        for f in c:
            row=json.loads(f.read_text())
            w=f.parent/f"step{row['final_ckpt']}.pt"
            assert hashlib.sha256(w.read_bytes()).hexdigest()==row["checkpoint_sha"], w
        for a in (p/"predictions.jsonl",p/"endpoint_metrics.jsonl",p/"per_case.jsonl",p/"singlepoints.jsonl"):
            if a.exists():
                with a.open() as f:
                    assert all(json.loads(line)["id"] not in uids for line in f), a
    for path in (data/"B_pairs.jsonl",data/"A_train.jsonl",HOME/"I07/independent_first_step/pairs.jsonl"):
        with path.open() as f:
            for l in f:
                a=json.loads(l)
                assert a["raw_sha"] not in hashes and a["cif_sha"] not in labels
    assert all(float(r["gpu_h"])==0. for r in summ)
    print("Evidence rows 20/20; complete new direction bundles 16/16; final-holdout leakage checks PASS; GPU h=0")


if __name__=="__main__":
    main()
