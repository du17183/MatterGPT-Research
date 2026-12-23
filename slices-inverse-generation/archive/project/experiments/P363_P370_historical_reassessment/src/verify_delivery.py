"""Validate the P363–P370 result bundle, source seals, and scope assertions."""
import ast
import csv
import hashlib
import json
from pathlib import Path

R=Path(__file__).resolve().parents[1]
REQUIRED=("README.md","Historical_Evidence_Ledger.csv","Historical_Stop_Reassessment.csv","Reopened_Directions.csv",
          "Five_Directions_Comparison.csv","C2_Runtime_Results.csv","Ordered_FD_Results.csv","Backtracking_Results.csv",
          "Tokenizer_Results.csv","Pareto_Search_Results.csv","Paired_Effects.csv","Independent_Confirmation.csv",
          "Literature_Novelty_Audit.md","Claim_Evidence_Matrix.md","Top5_Ranking.md",
          "Second_Contribution_Ranking.md","Thesis_Recommendation.md","GO_STOP_Decision.md",
          "Next_20_Directions_Registry.csv")
def rows(path):
    with path.open(newline="") as f:return list(csv.DictReader(f))
def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()

def main():
    for f in REQUIRED:
        assert (R/f"P370_{f}").stat().st_size>0,f
    for p in (R/"src").glob("*.py"):
        ast.parse(p.read_text(),filename=p.name)
    for p in R.glob("*.csv"):
        with p.open(newline="") as f:
            reader=csv.reader(f);n=len(next(reader))
            assert all(len(row)==n for row in reader),p
    hold=json.loads((R/"raw/fd_identity_audit.json").read_text())
    assert hold["count"]==64 and not hold["overlap"]
    for old in hold["scanned"]:
        assert sha(R.parent/old["path"])==old["sha256"]
    c=json.loads((R/"raw/c2_correctness.json").read_text())
    assert c["old"]["prefixes"]==26299 and c["old"]["successors"]==591918
    assert c["new_groups"]==128 and c["new"]["prefixes"]==17893
    d=json.loads((R/"raw/pilot_summary.json").read_text())
    for group,key in (("independent","B1 vs B6"),("tiling_confirm","B6 vs B11")):
        q=d["fd"][group][key]
        assert q["attempted_pairs"]==q["strict_pairs"]==64 and q["same_cif_written"]==49
        assert q["wall"]["n_pairs"]==64
    assert d["fd"]["independent"]["B1 vs B6"]["wall"]["lo95"]>0
    assert d["fd"]["tiling_confirm"]["B6 vs B11"]["wall"]["lo95"]<-.05
    a=rows(R/"P370_Ordered_FD_Results.csv")
    assert len(a)==478 and all(r["status"] not in ("NOT_RUN_OR_PENDING","TIMEOUT","WORKER_EXCEPTION","WORKER_DIED") for r in a)
    assert all(int(r["materialized_F"])<=15000 for r in a)
    for mode,n in (("endpoints",8),("repair_endpoints",12)):
        assert len(list((R/"raw/ordered_fd"/mode).glob("replays/*/*/receipt.json")))==n
    assert len(json.loads((R/"raw/tokenizer_smoke.json").read_text())["requests"])==16
    assert len(rows(R/"P365_Online_Search_Smoke.csv"))==6
    assert all(float(r["gpu_hours"])==0 for r in rows(R/"P370_Compute_Ledger.csv"))
    hist=json.loads((R/"raw/history_counts.json").read_text())
    assert len(rows(R/"P370_Historical_Evidence_Ledger.csv"))==hist["artifacts"]
    assert len(rows(R/"P370_Historical_Stop_Reassessment.csv"))==hist["verdict_mentions"]
    print("PASS: requested reports, CSV schema, source identity, 478 P96 arm receipts, 20 additional P96 endpoints, C2, runtime scopes")
if __name__=="__main__":
    main()
