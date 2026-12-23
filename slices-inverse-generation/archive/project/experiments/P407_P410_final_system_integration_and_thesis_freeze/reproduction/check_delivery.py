"""Verify integrated outputs, summary invariants and byte-identical sealing."""
from pathlib import Path
import csv,json,hashlib,sys

root=Path(__file__).resolve().parents[1]
f=root/"P410_final_thesis_experiments"
p=root/"P408_C2_B3_system_factorial"

def rows(name):
    with name.open() as fp:
        return list(csv.DictReader(fp))

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as fp:
        for chunk in iter(lambda:fp.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()

def logic():
    expected={ "README.md","Final_Experiment_Summary.md","C2_Final_Evidence.csv","B3_Final_Evidence.csv",
        "System_Four_Arm_Results.csv","End_to_End_Runtime.csv","Fixed_Budget_Results.csv","System_Interaction_Analysis.csv",
        "Timing_Robustness.csv","Structure_Size_Analysis.csv","Budget_Sensitivity.csv","Numerical_Consistency.csv",
        "Quality_Diversity_Results.csv","Paired_Effects.csv","Compute_Cost_Summary.md","Final_Thesis_Contributions.md",
        "Thesis_Chapter_5.md","Literature_Comparison.md","Claim_Evidence_Matrix.md","Thesis_Figure_Index.md",
        "Thesis_Table_Index.md","Reproduction_Guide.md","Frozen_Component_Manifest.csv","Thesis_Limitations.md",
        "GO_STOP_Decision.md","Remaining_Gaps.md"}
    absent={n for n in expected if not (f/("P410_"+n)).is_file()}
    assert not absent,absent
    m=rows(p/"P408_Fixed_Request_Results.csv")
    for phase,requests in (("pilot",288),("formal",768)):
        s=[r for r in m if r["phase"]==phase]
        if phase=="formal" and not s:
            assert "CONDITIONAL_GO" in (f/"P410_GO_STOP_Decision.md").read_text()
            continue
        assert len(s)==4 and all(int(r["requests"])==requests for r in s),s
        for u,v in ((0,2),(1,3)):
            if s[u]["pools"]==s[u]["bridged_pools"]==s[v]["bridged_pools"]:
                for j in ("raw_valid_count","d4_valid_count","d4_unique_across_checkpoints_per_target","d4_joint_hit_count"):
                    assert s[u][j]==s[v][j], (phase,j)
    raw=rows(p/"P408_Output_Consistency.csv")
    for r in raw:
        if r["both_cif"]=="True" and r["exact_pair"]=="True":
            assert r["cif_bytes_equal"]=="True",r["record_id"]
    b=rows(p/"P408_Fixed_Budget_Results.csv")
    if all(r.get("arm") for r in b):
        arms={r["arm"] for r in b}
        assert len(b)==12 and arms=={"A0","A1","A2","A3"}
        for a in arms:
            for k in ("finished_pools","d4_slots_delivered","reasonable_unique"):
                v=[int(r[k]) for r in sorted(b,key=lambda x:float(x["budget_s"])) if r["arm"]==a and r[k]]
                assert v==sorted(v),(k,a)
    assert all((root/"tables"/f"Table_{i:02d}.{ext}").is_file()
               for i in range(1,16) for ext in ("md","csv","tex"))
    print("PASS delivery invariants",len(m),"arm rows",len(raw),"measured pairs",len(b),"budget rows")

def verify_list(path):
    for line in path.read_text().splitlines():
        h,file=line.split("  ",1)
        assert sha(root/file)==h,file
    print("PASS SHA256 verification",len(path.read_text().splitlines()))

if __name__=="__main__":
    logic()
    if len(sys.argv)>1:
        verify_list(root/"SHA256SUMS")
