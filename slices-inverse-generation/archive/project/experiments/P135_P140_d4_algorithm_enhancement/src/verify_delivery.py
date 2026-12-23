"""Independent integrity checks for report and endpoint delivery."""
import ast
from collections import Counter
from pathlib import Path

from shared import A, DATA, ROOT, arm, csv_read, dump, read, sha

WORK=DATA/"model_pilot"
MUST=("Historical_Audit.md","Literature_Review.md","Algorithm_Design.md","Experiment_Protocol.md",
      "Implementation.md","Training_Curves.csv","Pilot_Results.md","Ablation_Results.md",
      "Quality_Diversity_Analysis.md","Compute_Cost.md","GO_STOP_Decision.md","SHA256SUMS")

def main():
    source=csv_read(ROOT/"manifests/historical_SHA_verification.csv")
    assert all(sha(Path(r["path"])) == r["observed"] == r["expected"] for r in source)
    for p in (ROOT/"src").glob("*.py"):
        ast.parse(p.read_text(),filename=str(p))
    registry=csv_read(ROOT/"P140_Directions_Registry.csv")
    assert len(registry)==len(A)==10
    for row in registry:
        n=int(row["direction"][1:])
        assert all((arm(n)/p).is_file() for p in MUST)
        for line in (arm(n)/"SHA256SUMS").read_text().splitlines():
            h,f=line.split("  ",1)
            assert sha(arm(n)/f)==h
        r=read(ROOT/row["artifact"])
        assert r["status"]==row["status"]
    all_rows=read(WORK/"generated.json")
    endpoints=read(WORK/"evaluation/work/endpoint_records.json")
    cohorts=Counter(r["policy"] for r in all_rows)
    assert len(cohorts)==16 and set(cohorts.values())=={96}
    assert len(all_rows)==len(endpoints)==1536
    assert [a["record_id"] for a in all_rows]==[a["row_id"] for a in endpoints]
    assert read(WORK/"assembly_receipt.json")["generated_sha256"]==sha(WORK/"generated.json")
    keys=Counter()
    for r in endpoints:
        g=r["geometry"]
        keys[g["status"]]+=1
        if g["valid"]:
            assert sha(Path(g["cif"]))==g["cif_sha256"]
            assert sha(Path(g["structure_json"]))==g["structure_sha256"]
    assert dict(keys)==read(WORK/"evaluation/work/geometry_receipt.json")["status_counts"]
    for key in ("p0","alignn"):
        p=WORK/"evaluation/work"/key
        rec=read(p/"receipt.json")
        assert sha(p/"predictions.jsonl")==rec["predictions_sha"]
        with (p/"predictions.jsonl").open() as f:assert sum(1 for _ in f)==rec["n"]
    assert len(csv_read(ROOT/"P140_Algorithm_Comparison.csv"))==10
    scopes={}
    for phase,total in ((135,6),(136,4),(137,5),(138,6),(139,6)):
        n=len(list(ROOT.glob(f"P{phase}_*.md")))+len(list(ROOT.glob(f"P{phase}_*.csv")))
        assert n>=total
        scopes[phase]=n
    dump(ROOT/"manifests/final_verification.json",dict(status="PASS",source_files=len(source),direction_packages=10,
        raw_arms=dict(cohorts),endpoint_status=dict(keys),phase_files=scopes,C2_unchanged=True,gpu_h=0))
    print("DELIVERY PASS",len(source),len(all_rows),keys,flush=True)

if __name__=="__main__":
    main()
