"""Check requested artifacts, raw/cohort consistency and archived sha256 manifests."""
from collections import Counter
from pathlib import Path
import csv
import json
from hashlib import sha256

R=Path(__file__).resolve().parents[1]
F=R/"P337_final_report"
A=R/"P314_p96_source_and_runtime_audit"
def rows(path):
    with path.open() as f:return list(csv.DictReader(f))
def check_sha(path):
    expected=[line.split("  ",1) for line in path.read_text().splitlines()]
    for h,p in expected:
        if sha256((path.parent/p).read_bytes()).hexdigest()!=h:
            raise AssertionError(f"{path}: {p}")
    return len(expected)
def main():
    required_dirs=["Algorithm.md","Implementation.md","Baseline_Results.csv","Correctness_Results.csv",
        "Performance_Results.csv","Failure_Analysis.md","Compute_Cost.md","GO_STOP_Decision.md","SHA256SUMS"]
    good=[]
    for i in range(1,21):
        p=R/f"P{i+316}_direction_{i:02d}"
        assert all((p/name).is_file() for name in required_dirs),p
        good.append(check_sha(p/"SHA256SUMS"))
    files=[p.name for p in F.iterdir() if p.is_file()]
    assert len(files)==24,files
    report=rows(F/"P337_20_Directions_Comparison.csv")
    assert [x["id"] for x in report]==[f"D{i:02d}" for i in range(1,21)]
    assert set(x["verdict"] for x in report)<={"STOP","CONDITIONAL_GO","IMPLEMENTATION_BLOCKED","INCONCLUSIVE"}
    held=rows(F/"P337_Independent_Confirmation.csv")
    assert len(held)==108 and len({x["case_id"] for x in held})==36
    for h in held:
        if h["arm"]=="R":
            assert all(h[f]=="True" for f in ("same_status","same_cif_sha","same_geometry","same_p96_graph","same_residual","same_objective_calls"))
        if h["cif"]:
            assert sha256(Path(h["cif"]).read_bytes()).hexdigest()==h["cif_sha256"]
    base=rows(A/"P314_Endpoint_Profile.csv")
    assert len(base)==84 and sum(r["byte_match"]=="True" for r in base)==61
    discovery=json.loads((R/"manifests/discovery.json").read_text())
    test=json.loads((R/"manifests/heldout_roster.json").read_text())
    for key in ("graph_sha","input_sha","e2"):
        assert set(a[key] for a in discovery if a[key]).isdisjoint(a[key] for a in test if a[key])
    p314=check_sha(A/"P314_SHA256SUMS")
    p337=check_sha(F/"SHA256SUMS")
    print(f"All 24 P337 files, 20 direction folders, {sum(good)} direction checks, {p314} P314 checks, {p337} P337 checks")
    print(f"84 discovery and 108 heldout runs audited; {Counter(x['verdict'] for x in report)}")
if __name__=="__main__":main()
