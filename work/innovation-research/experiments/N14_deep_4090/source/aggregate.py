"""Join real receipts, aggregate by composition, and keep denominator and clocks visible."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import argparse
import csv
import gzip
import json
from math import isfinite
import sys
import numpy as np

from pymatgen.analysis.structure_matcher import StructureMatcher
from pymatgen.core import Structure

args=argparse.ArgumentParser()
args.add_argument("lab",type=Path)
p=args.parse_args().lab
def read(rel):
    with (p/rel).open() as h:
        return list(csv.DictReader(h))
def write(rel,rows):
    if not rows:
        return
    with (p/rel).open("w") as h:
        w=csv.DictWriter(h,list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def timefile(t):
    if not t.is_file():
        return None
    try:
        w,u,s,c=t.read_text().splitlines()[-1].split(",")
        return float(w),float(u)+float(s),int(c)
    except (ValueError,IndexError):
        return None

matcher=StructureMatcher(ltol=.2,stol=.3,angle_tol=5,primitive_cell=True,scale=True,attempt_supercell=False)
@lru_cache
def structure(name):
    return Structure.from_file(name)
@lru_cache
def match(left,right):
    a,b=structure(left),structure(right)
    return bool(matcher.fit(a,b) and matcher.fit(b,a))

def metric(x,t):
    phase=x.get("result",{})
    d=phase.get("diagnostics",{})
    s=(x.get("stages") or [{}])[0]
    deep=s.get("deep_costs",{})
    wall=phase.get("wall_s",t[0])
    sample=s.get("parity_probe_wall_s",0.)
    obs=x.get("events",[])
    phase_cost=lambda keys:sum(i["seconds"] for i in obs if i["stage"] in keys)
    return dict(case=x.get("case"),index=x.get("index"),arm=x.get("arm"),status=phase.get("status",f"exit_{t[2]}"),
        reason=phase.get("reason"),legacy_status=d.get("legacy_status"),legacy_reason=d.get("legacy_error"),
        wall_p96_s=max(0.,wall-sample),raw_p96_s=wall,cold_process_s=t[0],cpu_core_s=t[1],exit_code=t[2],
        solver_hook_s=s.get("hook_solver_wall_s"),common_probe_s=sample,
        full_jacobian=deep.get("full_n",s.get("jacobian_calls")),
        residual_evaluations=deep.get("value_n",s.get("residual_calls")),
        analytic_rows=deep.get("rows_n"),analytic_metric_blocks=deep.get("metric_n"),
        secant_n=deep.get("secant_n"),native_scalar_calls=deep.get("native_n",s.get("native_guard_calls")),
        b3_physical_scalar_calls=s.get("physical_scalar_evaluations"),linear_solves=deep.get("linear_n"),
        linear_s=deep.get("linear_s"),exact_jacobian_s=deep.get("full_s"),partial_jacobian_s=deep.get("rows_s"),
        residual_compute_s=deep.get("value_s"),secant_s=deep.get("secant_s"),controller_s=deep.get("control_s"),
        derivative_elements=deep.get("derivative_elements"),branch_switches=s.get("branch_changes"),
        first_active_pairs=s.get("active_pairs_initial"),f_end=s.get("fallback_native_terminal",s.get("f_end")),
        stage_optimizer_success=s.get("success"),fallback=bool(s.get("fallback")),
        extra_exact_polish=bool(s.get("polish")),
        fallback_solver_s=s.get("fallback_b3",{}).get("stage2_wall_s"),
        graph=phase.get("graph_cert_sha256"),cif=phase.get("cif"),
        relax_converged=d.get("relax_converged"),
        topology_s=phase_cost({"simple_cycle_basis","get_lattice_basis","get_cocycle_basis","get_metric_tensor","lattice_arcs"}),
        gfnff_s=phase_cost({"get_inner_p_target"}),nequip_s=phase_cost({"relax","relax_large_cell1","relax_large_cell2"}),
        check_readback_s=d.get("cif_parse_s"),support="P96_ENTRYPOINT")

def gather(folder):
    by={}
    for clock in sorted((p/folder).glob("*.time")):
        elapsed=timefile(clock)
        if elapsed is None:
            continue
        rel=clock.stem
        idx,arm=rel.split("-",1)
        f=clock.parent/rel/"receipt.json"
        x=json.loads(f.read_text()) if f.exists() else {"case":idx,"index":int(idx[1:]),"arm":arm}
        row=metric(x,elapsed)
        by[row["index"],row["arm"]]=row
    return by

def pair(by,arms,controls):
    detailed=[]
    output=[]
    for arm in arms:
        for a in controls:
            if a==arm:
                continue
            group=[]
            for (i,v),x in sorted(by.items()):
                if v!=arm or (i,a) not in by:
                    continue
                y=by[i,a]
                gate=(x["cif"],y["cif"])
                dx=x["f_end"]
                dy=y["f_end"]
                row=dict(case=x["case"],slot=i,arm=arm,control=a,s=x["wall_p96_s"],control_s=y["wall_p96_s"],
                    s_cold=x["cold_process_s"],control_s_cold=y["cold_process_s"],candidate_status=x["status"],control_status=y["status"],
                    candidate_success=x["status"]=="UNIQUE_CIF",control_success=y["status"]=="UNIQUE_CIF",
                    same_graph=x["graph"]==y["graph"] if x["graph"] is not None and y["graph"] is not None else None,
                    match=match(*gate) if all(gate) else None,
                    obj_violation=dx>dy+max(1e-8,.01*abs(dy)) if dx is not None and dy is not None else None,
                    f_candidate=dx,f_control=dy,relax_converged=x["relax_converged"],reference_converged=y["relax_converged"],
                    candidate_fallback=x["fallback"],cpu_s=x["cpu_core_s"],full_j=x["full_jacobian"],
                    jac_time_s=x["exact_jacobian_s"],partial_time=x["partial_jacobian_s"],hook_s=x["solver_hook_s"],
                    control_hook_s=y["solver_hook_s"],branch=x["branch_switches"])
                group.append(row)
                detailed.append(row)
            if not group:
                continue
            v=np.array([x["s"] for x in group])
            b=np.array([x["control_s"] for x in group])
            rng=np.random.default_rng(4662026)
            k=rng.integers(0,len(v),(20000,len(v)))
            ci=np.quantile(1-v[k].sum(-1)/np.maximum(b[k].sum(-1),1e-12),[.025,.975])
            output.append(dict(arm=arm,control=a,n=len(v),effect=1-v.sum()/max(1e-12,b.sum()),ci_low=ci[0],ci_high=ci[1],
                 candidate_cif_n=sum(r["candidate_success"] for r in group),control_cif_n=sum(r["control_success"] for r in group),
                 reasonable_loss=sum(r["control_success"] and not r["candidate_success"] for r in group),
                 structural_matches=sum(r["match"] is True for r in group),structure_pair_n=sum(r["match"] is not None for r in group),
                 graph_change=sum(r["same_graph"] is False for r in group),objective_pairs=sum(r["obj_violation"] is not None for r in group),
                 objective_violation=sum(r["obj_violation"] is True for r in group),fallbacks=sum(r["candidate_fallback"] for r in group),
                 jacobian_total_s=sum(r["jac_time_s"] or 0. for r in group),partial_jacobian_s=sum(r["partial_time"] or 0. for r in group),
                 full_jacobian_calls=sum(r["full_j"] or 0 for r in group),cpu_core_s=sum(r["cpu_s"] for r in group),
                 hook_sum_s=sum(r["hook_s"] or 0. for r in group),reference_hook_sum_s=sum(r["control_hook_s"] or 0. for r in group),
                 branch_events=sum(r["branch"] or 0 for r in group)))
    return output,detailed

def names(a):
    return sorted({k[1] for k in a})

fixed=("deep_p2","deep_p4","deep_p8","deep_p16")
a=gather("development/strong")
b=gather("development/mechanisms")
learn=gather("development/full_learning")
external=gather("confirmation/p96")
lock_path=p/"confirmation/execution_lock.json"
lock=json.loads(lock_path.read_text()) if lock_path.exists() else {}
for data,folder,controls in (
    (a,"development/strong",("b3","trf_jac",*(fixed if lock else ("deep_p2",)))),
    (b,"development/mechanisms",("b3","trf_jac","deep_p2","deep_full","deep_trf_slots")),
    (learn,"development/full_learning",("trf_jac","deep_p2","deep_COMB01")),
    (external,"confirmation",tuple(dict.fromkeys(("b3","trf_jac",lock.get("selected_fixed","deep_p2"),
        lock.get("ablation","deep_full"),lock.get("strongest_end_to_end_mature","trf_jac")))))):
    if not data:
        continue
    write(f"{folder}/Raw_P96_Arms.csv",list(data.values()))
    o,d=pair(data,names(data),controls)
    write(f"{folder}/Paired_Results.csv",o)
    write(f"{folder}/Paired_Requests.csv",d)
    if folder=="development/strong":
        write("N14_Strong_Baseline_Comparison.csv",[r for r in o if r["control"]=="b3"])
    if folder=="confirmation":
        write("Independent_Confirmation_Results.csv",o)

replayed=[json.loads(f.read_text()) for f in sorted((p/"development/replay").glob("*.json"))]
branch=[]
trace=[]
cost=[]
def trace_row(case,split,arm,event,scope):
    c=event.get("cost",{})
    return dict(case=case,split=split,arm=arm,scope=scope,iteration=event.get("k"),
        scalar_objective=event.get("f",event.get("objective")),residual_norm=event.get("residual_norm"),
        projected_gradient_norm=event.get("gradient"),variable_step=event.get("variable_step"),
        jacobian_total_refreshes=c.get("full_n"),jacobian_age_before=event.get("age_before"),
        jacobian_age_after=event.get("age_after"),total_full_jacobian_s=c.get("full_s"),
        total_local_jacobian_s=c.get("rows_s"),total_secant_s=c.get("secant_s"),total_residual_s=c.get("value_s"),
        total_linear_s=c.get("linear_s"),radius=event.get("radius",event.get("radius_after")),accepted=event.get("accepted"),
        actual=event.get("actual"),predicted=event.get("predicted"),rho=event.get("rho",event.get("ratio")),
        secant_error=event.get("eta"),active_repulsive_pairs=event.get("active_pairs"),
        switching_rows=event.get("branch_count"),fallback_signature_changed=event.get("branch_changed"),
        changed_residual_row_ids=json.dumps(event.get("branch_rows")) if "branch_rows" in event else "",
        branch_jac_relative_after=event.get("branch_jac_relative_after"),
        remaining_budget=event.get("steps_left"),action=event.get("action"),reason=event.get("reason"),
        total_measured_kernels_s=sum(v for k,v in c.items() if k.endswith("_s")) if c else None)
for r in replayed:
    cid=r["case"]
    split=r["split"]
    for mode,ts in r["trace"].items():
        changes=[j for j,t in enumerate(ts) if t["branch_count"]]
        for q in ts:
            trace.append(trace_row(cid,split,mode,q,"DETAILED_STAGE2"))
        branch.append(dict(case=cid,split=split,arm=mode,iterations=len(ts),any_switch=bool(changes),
                           switch_attempts=len(changes),distinct_residual_rows=len({i for j in changes for i in ts[j]["branch_rows"]}),
                           affected_rows_total=sum(ts[j]["branch_count"] for j in changes),
                           rejected_switch_steps=sum(not ts[j]["accepted"] for j in changes),
                           rejection_next_step=sum(j+1<len(ts) and not ts[j+1]["accepted"] for j in changes)))
    for a in r["timing"]:
        d=a["cost"]
        cost.append(dict(case=cid,split=split,arm=a["mode"],scope="LIGHT_STAGE2",
            solver_s=a["median_s"],full_jacobian_n=d.get("full_n"),full_jacobian_s=d.get("full_s"),
            local_jacobian_n=d.get("rows_n"),local_jacobian_s=d.get("rows_s"),metric_jacobian_n=d.get("metric_n"),
            metric_jacobian_s=d.get("metric_s"),secant_n=d.get("secant_n"),secant_s=d.get("secant_s"),
            residual_n=d.get("value_n"),residual_s=d.get("value_s"),linear_n=d.get("linear_n"),linear_s=d.get("linear_s"),
            native_scalar_n=d.get("native_n"),native_scalar_s=d.get("native_s"),derivative_elements=d.get("derivative_elements")))
for f in sorted((p/"development/iteration_detail").glob("*/receipt.json")):
    r=json.loads(f.read_text())
    s=(r["stages"] or [{}])[0]
    if r["arm"]=="b3":
        g=f.parent/"trace_0.json.gz"
        if g.is_file():
            with gzip.open(g,"rt") as h:
                raw=json.load(h)
            for i,fg in enumerate(raw["fg"]):
                trace.append(trace_row(r["case"],"D_dev","b3",dict(k=i,f=fg[2],action=str(fg[0]),
                                      reason="FG request; raw trace holds objective/variable/gradient hashes"),"FROZEN_D01_B3_FG"))
    else:
        for i,x in enumerate(s.get("trace",[])):
            trace.append(trace_row(r["case"],"D_dev",r["arm"],dict(k=i,**x) if "k" not in x else x,"DETAILED_P96"))
write("N14_Iteration_Trace.csv",trace)
write("N14_Branch_Switch_Statistics.csv",branch)
write("N14_Jacobian_Cost_Breakdown.csv",cost)
write("datasets/D_branch_selected.csv",[r for r in branch if r["split"]=="D_branch_pool" and r["arm"]=="p8" and r["any_switch"]])
if replayed:
    rb=[]
    for r in replayed:
        for x in r["row_timing"]:
            rb.append(dict(case=r["case"],split=r["split"],**x))
    write("development/True_Row_Column_Timing.csv",rb)
    b1=[]
    for r in replayed:
        for x in r["coupling"]:
            b1.append(dict(case=r["case"],split=r["split"],**x))
    write("development/N15_Coupling_Values.csv",b1)
closed=[]
for file in sorted((p/"development/closed_loop").glob("lane*.csv")):
    closed+=read(str(file.relative_to(p)))
write("development/Controller_Closed_Loop_Per_Composition.csv",closed)
comb=[]
groups=("COMB01","COMB02","COMB03","COMB04","COMB05")
for arm,base in zip(groups,("B","COMB01","E","COMB03","F")):
    z=[]
    for r in replayed:
        if r["split"]!="D_dev":
            continue
        available={v["mode"]:v for v in r["timing"]}
        z.append(dict(candidate=available[arm],control=available[base]))
    if z:
        comb.append(dict(combination=arm,ablation=base,n=len(z),scope="CAPTURED_STAGE2",
            relative_speed=1-sum(x["candidate"]["median_s"] for x in z)/sum(x["control"]["median_s"] for x in z),
            candidate_converged=sum(x["candidate"]["success"] for x in z),
            control_converged=sum(x["control"]["success"] for x in z)))
if b:
    for x in pair(b,("deep_trf_rows","deep_COMB01","deep_COMB03"),("deep_trf_slots","deep_E","deep_B"))[0]:
        comb.append(dict(combination=x["arm"],ablation=x["control"],n=x["n"],scope="REAL_P96",
            relative_speed=x["effect"],candidate_converged=x["candidate_cif_n"],control_converged=x["control_cif_n"]))
if learn:
    chosen="deep_learned_MLP_46602"
    for x in pair(learn,(chosen,),("deep_COMB01","deep_p2","trf_jac"))[0]:
        comb.append(dict(combination="COMB06_COMB08_MLP_control_with_safe_fallback",ablation=x["control"],n=x["n"],scope="REAL_P96",
                         relative_speed=x["effect"],candidate_converged=x["candidate_cif_n"],control_converged=x["control_cif_n"]))
comb.append(dict(combination="COMB07_learning_partial_action",ablation="reuse/full_only",n="",
                 scope="NOT_RUN_NO_CLOSED_LOOP_LOCAL_ADVANTAGE",relative_speed="",candidate_converged="",control_converged=""))
write("N14_Combination_Ablation.csv",comb)
print("endpoints",len(read("development/strong/Raw_P96_Arms.csv")),len(b),len(learn),len(external),"trace_rows",len(trace),"counterparts",len(closed))
