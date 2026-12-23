"""Verify artifact identities, sample coverage and budget counts before final sealing."""
from collections import Counter
from pathlib import Path
import csv
import json
from statistics import median
from p400_common import OUT,EX,read,sha,key,table

def main():
    development=read(OUT/"manifests/development.json")
    independent=read(OUT/"manifests/independent.json")
    assert not ({j["composition"] for j in development}&{j["composition"] for j in independent})
    assert len({j["composition"] for j in development+independent})==len(development+independent)
    for r in csv.DictReader((OUT/"manifests/source_lock.csv").open()):
        assert sha(r["path"])==r["sha256"], r["path"]
    details=[]
    corrections=[]
    passes=[]
    stage_count=0
    for batch in sorted((OUT/"raw").glob("*/batch.json")):
        scope=batch.parent.name
        d=read(batch)
        rows=list(batch.parent.glob("*/*/receipt.json"))
        assert len(rows)==d["n"], (scope,len(rows),d)
        case_count=len({q.parent.parent.name for q in rows})
        stages=[]
        statuses=Counter()
        cpu_active=0.
        for p in rows:
            r=read(p)
            statuses[r["status"]]+=1
            cpu_active+=r.get("cpu_s") or 0.
            stages.extend(r["optimizer"])
            for opt in r["optimizer"]:
                budget=opt["physical_budget"]
                if budget:
                    assert opt["physical_scalar_evaluations"]<=budget,(r["case"],r["arm"],opt)
                if opt["task"]=="PHYSICAL_BUDGET_ATOMIC_FG":
                    # Verified for real strict witness logs: the only false
                    # positive is the final unsuccessful no-dispatch call.
                    rj=opt["rejected_complete_fg"]
                    assert rj==1 and opt["cache_hits"]>=1
                    corrections.append(dict(scope=scope,case=r["case"],arm=r["arm"],receipt=str(p),
                       optimizer_budget=budget,physical_scalar_evaluations=opt["physical_scalar_evaluations"],
                       raw_cache_hits=opt["cache_hits"],corrected_cache_hits=opt["cache_hits"]-1))
            if r.get("cif"):
                assert sha(r["cif"])==r["cif_sha"],r["cif"]
        stage_count+=len(stages)
        details.append(dict(scope=scope,jobs=len(rows),cases=case_count,cpu_core_ids=d["cpu_cores"],
           outer_wall_s=d["wall_s"],active_process_cpu_s=cpu_active,gpu_h=d["gpu_h"],
           stage2_optimizer_calls=len(stages),stage2_physical_scalar=sum(v["physical_scalar_evaluations"] for v in stages),
           statuses=dict(statuses)))
    table(OUT/"manifests/compute_accounting.csv",details)
    if corrections:
        table(OUT/"manifests/Cache_Counter_Corrections.csv",corrections)
    assert sum(x["gpu_h"] for x in details)==0.
    names={
      401:"B_Source_Audit Finite_Difference_Mathematics B_Algorithm_Flow Objective_Operation_Order Reduction_Order_Analysis NumPy_Divergence_Analysis B_Mechanism_Definition GO_STOP_Decision",
      402:"Batch_Size_Comparison Perturbation_Order_Results Chunking_Results Reduction_Order_Results Objective_Accuracy Gradient_Accuracy Solver_Trajectory_Results Final_Geometry_Results CPU_Thread_Results GO_STOP_Decision",
      403:"Physical_Evaluation_Counter Budget_Reservation_Algorithm Budget_Controller Native_Stop_Semantics Strict_Budget_Results Budget_Boundary_Tests Failure_Accounting Recovery_Accounting GO_STOP_Decision",
      404:"Batch_Size_Profile Adaptive_Batch_Algorithm Memory_Profile Workspace_Analysis Process_RSS Runtime_Comparison Trajectory_Consistency GO_STOP_Decision",
      405:"Test_Manifest Strong_Baseline_Results Objective_Consistency Gradient_Consistency Solver_Trajectory_Results Budget_Results Runtime_Results Memory_Results Geometry_Results Paired_Effects GO_STOP_Decision",
      406:"README Final_Algorithm_Definition Algorithm_Pseudocode Mathematical_Definition Correctness_Analysis Complexity_Analysis Batch_Size_Results Reduction_Order_Results Budget_Control_Results Memory_Results Strong_Baseline_Results Independent_Confirmation Paired_Effects Literature_Comparison Claim_Evidence_Matrix Thesis_Chapter_4 Thesis_Contribution_Definition Thesis_Recommendation GO_STOP_Decision",
    }
    for k,name in names.items():
        folder=next(OUT.glob(f"P{k}_*"))
        for f in name.split():
            p=[u for u in folder.glob(f"P{k}_{f}.*") if u.suffix in (".csv",".md",".py")]
            assert len(p)==1 and p[0].stat().st_size>0,(k,f,p)
            passes.append(dict(path=str(p[0].relative_to(OUT)),bytes=p[0].stat().st_size,status="PASS"))
    table(OUT/"manifests/delivery_checks.csv",passes)
    print(len(passes),"named deliverables",sum(r["jobs"] for r in details),"P96 jobs",stage_count,"Stage 2 solves")

if __name__=="__main__":
    main()
