"""Close the DFT evidence ledger from raw receipts after the resource guard."""
import csv
from pathlib import Path

from io111 import emit, read, save, sha

H=Path(__file__).resolve().parents[1]
D=H/"dft"
M=H/"manifests"
guard=read(M/"dft_resource_stop.json")
launch=read(D/"launch_lock.json")
assert sha(D/"dft_plan.csv")==launch["plan_sha"]
with (D/"dft_plan.csv").open() as f:
    plan=list(csv.DictReader(f))
observed={}
all_runs=[]
for r in plan:
    path=D/"calculations/SCF"/f'{r["id"]}_{r["preset"]}'
    if not path.is_dir():
        continue
    final=path/"status.json"
    snap=read(final) if final.is_file() else None
    if snap is None:
        raw=read(path/"metadata.json")
        cpu=None
        wall=guard["time_epoch"]-raw["start_utc_epoch"]
        status="INTERRUPTED_RESOURCE_GATE"
        energy=None
    else:
        assert r["preset"]=="L0" and snap["pass_execution"]
        cpu=snap["cpu_core_h"]
        wall=snap["wall_s"]
        status="TECHNICAL_L0_CONVERGED"
        energy=snap["total_energy_eV"]/int(r["sites"])
    x=r|dict(status=status,wall_s=wall,cpu_core_h=cpu,
             cpu_clock="GNU time" if cpu is not None else "unmetered after controlled interrupt",
             energy_eV_atom=energy,max_force_eV_A=snap.get("max_force_eV_A") if snap else None,
             available_for_scientific_DFT_pair=False,case=str(path.relative_to(H)),
             raw_input_sha=sha(path/"input.in"),raw_stdout_sha=sha(path/"stdout.log"),
             receipt_sha=sha(final) if snap else None)
    all_runs.append(x)
    observed.setdefault(r["id"],[]).append(x)
assert len(all_runs)==3 and sum(x["status"]=="INTERRUPTED_RESOURCE_GATE" for x in all_runs)==1
emit(D/"all_SCF_runs.csv",all_runs)
candidates={r["id"]:r for r in plan}
d=[]
for i,r in candidates.items():
    x=observed.get(i,[])
    a=next((q for q in x if q["status"]=="TECHNICAL_L0_CONVERGED"),{})
    d.append(dict(id=i,pair=r["pair"],source=r["source"],role=r["role"],formula=r["formula"],
                  input_cif=r["input_cif"],input_sha=r["input_sha"],
                  status="L0_TECHNICAL_ONLY" if a else "NOT_RUN_COST_GUARD",completed_L0=bool(a),
                  interrupted_L1=any(q["status"]=="INTERRUPTED_RESOURCE_GATE" for q in x),
                  energy_L0_eV_atom=a.get("energy_eV_atom"),MaxF_L0_eV_A=a.get("max_force_eV_A"),
                  L2_qualified=False))
emit(H/"P117_DFT_Results.csv",d)
s=guard["estimated_remaining_s"]
result=dict(status="BLOCKED",reason=f"首对两个 L0 实耗校准后，剩余计划预计 {s/3600:.2f} 小时，超 1.50 小时阶段预算。停止 L1 和后续作业",
     n_eligible=launch["n_eligible"],n_rostered=len(d),piloted_scf_runs=len(all_runs),accepted_L2=0,accepted_pairs=0,
     complete_coarse_pairs=1,wall_s=sum(x["wall_s"] for x in all_runs),actual_CPU_h=sum(x["cpu_core_h"] or 0 for x in all_runs),
     unmetered_runs=sum(x["cpu_core_h"] is None for x in all_runs),projected_remaining_s_with_headroom=s,
     technical_comparisons=[],paired_scf=[],gpu_h=0,
     resource_stop_sha=sha(M/"dft_resource_stop.json"),launch_lock_sha=sha(D/"launch_lock.json"))
save(M/"dft_decision.json",result)
print(result["reason"],flush=True)
