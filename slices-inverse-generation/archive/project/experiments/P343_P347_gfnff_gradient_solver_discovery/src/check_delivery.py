"""Verify raw record sizes, paired input identity and the resource-gated final package."""
from common import R,A,B,C,D,E,OLD,PRE,rows,jd,sh
from pathlib import Path
from collections import Counter
def main():
    require={
    A:"P96_Call_Chain.md GFNFF_Source_Audit.md Energy_Gradient_Interface.md LBFGSB_Interface.md Numerical_Variable_Definition.md Gradient_Implementation_Audit.csv GO_STOP_Decision.md",
    B:"Objective_Function_Profile.csv Gradient_Cost_Analysis.csv Finite_Difference_Analysis.csv Gradient_Accuracy.csv Convergence_Profile.csv Stage_Runtime.csv Amdahl_Analysis.csv Bottleneck_Attribution.md GO_STOP_Decision.md",
    C:"20_Directions_Registry.csv 20_Algorithm_Definitions.md Literature_Novelty_Audit.md Related_Work_Comparison.csv Feasibility_Analysis.csv Experiment_Protocols.md GO_STOP_Decision.md",
    E:"README.md GFNFF_Source_Audit.md Energy_Gradient_Interface.md Objective_Function_Profile.csv Gradient_Cost_Analysis.csv Finite_Difference_Analysis.csv Gradient_Accuracy.csv LBFGSB_Convergence_Analysis.md 20_Directions_Registry.csv 20_Directions_Comparison.csv 20_Directions_Results.md Algorithm_Definitions.md Correctness_Results.csv Performance_Results.csv Geometry_Quality.csv Paired_Effects.csv Independent_Confirmation.csv Compute_Cost_Summary.md Literature_Novelty_Audit.md Claim_Evidence_Matrix.md Second_Contribution_Ranking.md Thesis_Recommendation.md GO_STOP_Decision.md Next_20_Directions_Registry.csv"}
    for p,li in require.items():
        for n in li.split():assert (p/(p.name[:4]+"_"+n)).is_file(),(p,n)
    case=[r for r in rows(B/"P344_Gradient_Cost_Analysis.csv") if r["called"]=="True"]
    assert len(case)==18
    for name,n in (("fd_extra",49853),("base_f",1100),("nfev",50953),("exact_memo_hits_p338",49)):
        assert sum(int(r[name]) for r in case)==n
    corr=rows(D/"P346_Raw_Numerical_Checks.csv")
    assert set(Counter(r["id"] for r in corr).values())=={12} and len(corr)==240
    assert not any(r.get("runtime_error") for r in corr)
    for i in range(1,21):
        p=D/f"N{i:02}"
        assert set(z.name for z in p.iterdir())=={"Algorithm.md","Implementation.md","Correctness.csv","Baseline_Results.csv",
          "Performance_Results.csv","Geometry_Quality.csv","Failure_Analysis.md","Compute_Cost.md","GO_STOP_Decision.md"}
    for row in rows(D/"P346_N01_Endpoint_Timing.csv"):
        if row["cif"]:assert sh(Path(row["cif"]))==row["cif_sha"]
    assert len(rows(D/"P346_N01_Endpoint_Timing.csv"))==36
    trial=jd(R/"manifests/p346_endpoint_roster.json")
    confirm=jd(R/"manifests/independent_roster_from_P342.json")
    for k in ("graph_sha","input_sha","e2"):
        assert not {x[k] for x in trial if x[k]} & {x[k] for x in confirm if x[k]}
    state=rows(E/"P347_Independent_Confirmation.csv")
    assert len(confirm)==64 and state[0]["executed"]=="0"
    print("7 P343, 9 P344, 7 P345 and 24 P347 files verified before sealing")
    print("20×9 direction files, 240 numerical observations, 36 endpoint receipts and all CIF SHA validated")
    print("49,853+1,100=50,953 goals; 64 sealed independent requests not attempted")
if __name__=="__main__":main()
