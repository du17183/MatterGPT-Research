"""Validate artifacts and raw joins without executing any reconstruction."""
import csv
import json
from hashlib import sha256
from pathlib import Path
R=Path(__file__).resolve().parents[1]
C={
"P338_d01_p6_fair_comparison": "D01_P6_Source_Comparison.md Fair_Baseline_Protocol.md Paired_Runtime.csv Cache_Analysis.csv Geometry_Consistency.csv Failure_Analysis.md GO_STOP_Decision.md",
"P339_computation_dependency_reuse":"P96_Computation_DAG.md Dependency_Manifest.csv Reusable_Computation.csv Cache_Key_Definition.md Invalidation_Protocol.md Shared_Computation_Results.csv Correctness_Results.csv GO_STOP_Decision.md",
"P340_lbfgsb_gfnff_algorithm_analysis":"LBFGSB_Profile.csv Convergence_Analysis.md Numerical_Condition.csv GFNFF_Profile.csv Objective_Gradient_Analysis.md Solver_Comparison.csv Geometry_Quality.csv GO_STOP_Decision.md",
"P341_new_algorithm_pilot":"Algorithm_Definitions.md Implementation_Report.md Baseline_Results.csv Pilot_Results.csv Paired_Effects.csv Quality_Guardrails.csv Compute_Cost.md GO_STOP_Decision.md",
"P342_independent_confirmation":"README.md D01_P6_Final_Comparison.md P96_Dependency_Analysis.md LBFGSB_Algorithm_Analysis.md GFNFF_Optimization_Analysis.md New_Algorithm_Definitions.md Independent_Results.csv Paired_Effects.csv Geometry_Quality.csv Compute_Cost_Summary.md Literature_Novelty_Audit.md Claim_Evidence_Matrix.md Second_Contribution_Ranking.md Thesis_Recommendation.md GO_STOP_Decision.md"
}
def csvs(n,s):p=next((R/n).glob("*"+s));return list(csv.DictReader(p.open()))
def main():
    root=list(C)
    for folder,names in C.items():
        for name in names.split():
            assert (R/folder/(folder[:4]+"_"+name)).is_file(),(folder,name)
    data=csvs(root[0],"Paired_Runtime.csv")
    assert len(data)==185
    assert sum(r["status"]=="TIMEOUT" and r["stratum"]=="archive_only" for r in data)==5
    num=csvs(root[2],"LBFGSB_Profile.csv")
    assert len(num)==24 and sum(int(r["nfev"]) for r in num if r["called"]=="True")==50953
    d=csvs(root[1],"Correctness_Results.csv")
    assert len(d)==864 and all(r["exact"]=="True" for r in d if r["arm"] in ("B3","B4","B5"))
    s=csvs(root[3],"Pilot_Results.csv");assert len(s)==63
    for r in [*s,*data]:
        if r.get("cif"):
            assert sha256(Path(r["cif"]).read_bytes()).hexdigest()==r["cif_sha"]
    check=csvs(root[3],"Quality_Guardrails.csv")
    right=[r for r in check if r["arm"]=="D01_partition"]
    fields=("same_status","same_graph","same_cif_sha","same_geometry_diagnostics","same_x_end","same_lbfgs_task","same_opt_calls","same_nequip_last")
    assert len(right)==9 and all(all(r[key]=="True" for key in fields) for r in right)
    assert sum(r["status"]=="UNIQUE_CIF" for r in s if r["arm"]=="D01_partition")==6
    dev=json.loads((R/"manifests/development.json").read_text())
    test=json.loads((R/"manifests/sealed.json").read_text())
    assert len(dev)==24 and len(test)==64
    for f in ("input_sha","graph_sha","e2"):
        assert {r[f] for r in dev if r[f]}.isdisjoint({r[f] for r in test if r[f]})
    no=csvs(root[4],"Independent_Results.csv")
    assert len(no)==1 and no[0]["state"]=="NOT_RUN_P341_GATE"
    assert not any((R/root[4]).rglob("receipt.json"))
    print("185 P338 and 63 P341 rows plus all CIF hashes validated; 864 P339 checks; all 46 requested stage deliverables present before final seals.")
    print("Independent roster size 64 with disjoint raw/graph/E2 keys; no independent reconstruction receipts.")
if __name__=="__main__":main()
