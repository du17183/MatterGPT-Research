"""Analyse cold/warm, physical-budget and scale accounting without mixing cohorts."""
from collections import defaultdict
from statistics import mean,median,stdev
from pathlib import Path
import re
import numpy as np
from campaign import ARMS,P406,exact_pair
from p400_common import OUT,EX,key,read,table,csvrows
from analyze import PHYSICAL,ci,weights

T=OUT/"P409_performance_robustness"
JOB=OUT/"manifests"
P400=EX/"P396_P400_final_second_contribution_validation"

def rec(phase,j,arm):
    return read(OUT/"raw"/phase/key(j["id"])/arm/"receipt.json")

def timing(group):
    return dict(p50_s=float(np.quantile(group,.5)),p95_s=float(np.quantile(group,.95)),
                avg_s=mean(group),sd_s=stdev(group) if len(group)>1 else None,
                cv=stdev(group)/mean(group) if len(group)>1 else None)

def phase_row(d):
    r=d.get("result",{})
    diag=r.get("diagnostics",{})
    p=diag.get("phase_seconds",{})
    full=d["wall_s"]
    stage2=sum(x["stage2_wall_s"]+x.get("init_s",0.) for x in d["optimizer"])
    s2=p.get("lbfgsb",stage2)
    force=sum(p.get(x,0.) for x in ("relax","relax_large_cell1","relax_large_cell2"))
    components=dict(gfnff_target_s=p.get("get_inner_p_target",0.),
                    coordinate_initializer_s=p.get("get_metric_tensor",0.),
                    matrix_build_s=diag.get("construct_s",0.),matrix_solve_s=diag.get("solve_s",0.),
                    stage2_total_s=s2,relax_s=force,cif_parse_s=diag.get("cif_parse_s",0.))
    rest=full-sum(components.values())
    # Timer categories are only treated as a partition when the measured sum independently closes.
    return components|dict(unattributed_s=rest if rest>=0 else None,partitions_close=rest>=0,
                           force_calls=d.get("force_calls",0), nested_nequip_calculator_s=d.get("force_s",0.),
                           median_fg_s=median([x["median_fg_s"] for x in d["optimizer"]
                                              if x.get("median_fg_s") is not None]) if any(
                                x.get("median_fg_s") is not None for x in d["optimizer"]) else None,
                           full_p96_s=full, finite_difference_total_s=None, cif_write_s=None)

def main():
    raw=[]
    numerical=[]
    repeat_sets=[]
    phase=[]
    cold=[]
    for count in (1,2,3):
        label="repeat"+str(count)
        if not (OUT/"raw"/label/"batch.json").exists():
            continue
        batch=read(OUT/"raw"/label/"batch.json")
        repeat_sets.append((count,batch))
        for j in read(JOB/"robustness_jobs.json"):
            a,b=(rec(label,j,m) for m in ARMS)
            exact=exact_pair(a,b)
            numerical.append(dict(case=j["id"],repeat=count,size=j["size_tertile"],exact=exact,
                                  both_cif=bool(a["cif_sha"] and b["cif_sha"]),
                                  cif_bytes_equal=a["cif_sha"]==b["cif_sha"],
                                  physical_d01=sum(x[PHYSICAL] for x in a["optimizer"]),
                                  physical_b3=sum(x[PHYSICAL] for x in b["optimizer"])))
            for m,row in zip(ARMS,(a,b)):
                diag=row["result"].get("diagnostics",{})
                opt=row["optimizer"]
                vals=dict(case=j["id"],arm=m,repeat=count,order=row["order"],size=j["size_tertile"],
                          speed=j["speed"],atoms=j["atoms"],status=row["status"],exact_pair=exact,
                          wall_s=row["wall_s"],cpu_s=row.get("cpu_s"),rss_kib=row.get("peak_kib"),
                          n_solver=len(opt),physical=sum(s[PHYSICAL] for s in opt),
                          dimensions=" ".join(str(s["solver_dimension"]) for s in opt),
                          stage2_s=sum(s["stage2_wall_s"] for s in opt),
                          working_bytes=max((s["working_array_estimated_bytes"] for s in opt),default=0),
                          load_start=batch["load_begin"],load_end=batch["load_end"])
                raw.append(vals)
                phase.append(dict(case=j["id"],arm=m,repeat=count,**phase_row(row)))
    table(T/"P409_Timing_Repeat_Results.csv",raw or [dict(status="NOT_RUN")])
    profile=[]
    if (OUT/"raw/profile_extended/batch.json").exists():
        probe_jobs=[next(j for j in read(JOB/"robustness_jobs.json") if j["size_tertile"]==i)
                    for i in (1,2,3)]
        for j in probe_jobs:
            sides=[rec("profile_extended",j,m) for m in ARMS]
            for m,side in zip(ARMS,sides):
                ref=rec("repeat1",j,m)
                opt=side["optimizer"]
                verify=exact_pair(ref,side) and exact_pair(*sides)
                profile.append(dict(case=j["id"],arm=m,size=j["size_tertile"],exact_same_math=verify,
                       stage2_full_s=sum(x["stage2_wall_s"] for x in opt),
                       objective_base_s=sum(x.get("profile_base_objective_s",0.) for x in opt) if verify else None,
                       perturbation_objective_s=sum(x.get("profile_perturbation_objective_s",0.) for x in opt) if verify else None,
                       fortran_driver_s=sum(x.get("profile_fortran_setulb_s",0.) for x in opt) if verify else None,
                       remaining_fd_driver_overhead_s=sum(x.get("profile_solver_and_fd_overhead_s",0.) for x in opt) if verify else None,
                       cif_write_s=side.get("cif_write_s") if verify else None,
                       full_p96_probe_wall_s=side["wall_s"],scope="Separate instrumentation, not main timing"))
    table(T/"P409_Extended_Phase_Probe.csv",profile or [dict(status="NOT_RUN")])
    table(T/"P409_Stage_Runtime_Breakdown.csv",phase or [dict(status="NOT_RUN")])
    table(T/"P409_Trajectory_Consistency.csv",numerical or [dict(status="NOT_RUN")])
    bycase=defaultdict(lambda:defaultdict(list))
    for r in raw:
        bycase[r["case"]][r["arm"]].append(r)
    contrasts=[]
    typed=[]
    for label in ("all",1,2,3,"fast","slow"):
        cases=[p for p in bycase.values() if label=="all" or label in
               (p[ARMS[0]][0]["size"],p[ARMS[0]][0]["speed"])]
        if not cases:
            continue
        for field in ("wall_s","stage2_s"):
            times=np.array([[median([r[field] for r in p[m]]) for m in ARMS] for p in cases])
            rng=np.random.default_rng(407410)
            idx=rng.integers(0,len(times),size=(20000,len(times)))
            e=1-times[:,1].sum()/times[:,0].sum()
            lo,hi=ci(1-times[idx,1].sum(axis=1)/times[idx,0].sum(axis=1))
            contrasts.append(dict(metric=field,group=label,cases=len(cases),observations=len(cases)*2*len(repeat_sets),
                                  d01_s=times[:,0].sum(),b3_s=times[:,1].sum(),relative_reduction=e,lo=lo,hi=hi))
            for arm in ARMS:
                var=[r[field] for p in cases for r in p[arm]]
                typed.append(dict(metric=field,group=label,arm=arm,n=len(var),**timing(var)))
    table(T/"P409_Paired_Effects.csv",contrasts or [dict(status="NOT_RUN")])
    table(T/"P409_Timing_Distribution.csv",typed or [dict(status="NOT_RUN")])
    if (JOB/"cold_results.json").exists():
        cold=read(JOB/"cold_results.json")
    table(T/"P409_Cold_Warm_Results.csv",cold or [dict(status="NOT_RUN",reason="No comparable new process startup run")])
    hist=read(P406/"manifests/independent.json")
    historical=[]
    hist_dir=P406/"raw/p405_native"
    for j in hist:
        found=[read(hist_dir/key(j["id"])/m/"receipt.json") for m in ARMS]
        so=found[0]["optimizer"]
        tokens=j["raw"].split()
        # The final triple grammar starts at the first addressable numeric token.
        cursor=next((i for i,w in enumerate(tokens) if w.isdigit()),len(tokens))
        edge_count=(len(tokens)-cursor)//3
        historical.append(dict(atoms=j["atoms"],case=j["id"],stage2=bool(so),periodic_edge_tokens=edge_count,
                               optimized_variables=sum(s["solver_dimension"] for s in so),
                               iterations=sum(s["nit"] for s in so),
                               physical=sum(s[PHYSICAL] for s in so),
                               d01_wall=found[0]["wall_s"],b3_wall=found[1]["wall_s"],
                               d01_stage2=sum(s["stage2_wall_s"] for s in so),
                               b3_stage2=sum(s["stage2_wall_s"] for s in found[1]["optimizer"]),
                               complete_exact=exact_pair(*found),both_cif=bool(found[0]["cif_sha"] and found[1]["cif_sha"]),
                               same_cif=found[0]["cif_sha"]==found[1]["cif_sha"]))
    table(T/"P409_Scale_Per_Case.csv",historical)
    size=[]
    groups=np.array_split(np.asarray(sorted(historical,key=lambda r:(r["atoms"],key(r["case"]))),dtype=object),3)
    for i,g in enumerate(groups,1):
        for metric in ("wall","stage2"):
            h=[r for r in g if metric=="wall" or r["stage2"]]
            old=np.array([r["d01_"+metric] for r in h])
            new=np.array([r["b3_"+metric] for r in h])
            ix=np.random.default_rng(407410).integers(0,len(h),size=(20000,len(h)))
            lo,hi=ci(1-new[ix].sum(axis=1)/old[ix].sum(axis=1))
            size.append(dict(size_group=i,atoms_min=min(r["atoms"] for r in g),atoms_max=max(r["atoms"] for r in g),
                             scope="P406 independent conditions, exploratory subgroups",metric=metric,n=len(h),
                             stage2_cases=sum(r["stage2"] for r in h),d01_s=old.sum(),b3_s=new.sum(),
                             times_reduced=1-new.sum()/old.sum(),lo=lo,hi=hi,
                             exact=sum(r["complete_exact"] for r in h),both_cif=sum(r["both_cif"] for r in h),
                             byte_equal=sum(r["both_cif"] and r["same_cif"] for r in h),
                             median_edges=median([r["periodic_edge_tokens"] for r in h]),
                             median_dim=median([r["optimized_variables"] for r in h]),
                             median_baseline_stage2_share=median(r["d01_stage2"]/r["d01_wall"] for r in h)))
    table(T/"P409_Structure_Size_Analysis.csv",size)
    memory=[dict(source="P409 repeated warm pool",case=r["case"],arm=r["arm"],repeat=r["repeat"],rss_kib=r["rss_kib"],
                 estimated_working_bytes=r["working_bytes"],note="Process high-water RSS; kernel array model is separate")
            for r in raw]
    for r in csvrows(P406/"P406_final_algorithm_and_thesis/P406_Independent_Confirmation.csv"):
        if r["arm"] in ARMS or r["arm"] in ("hard_serial","hard_original"):
            memory.append(dict(source="P406 independent",case="58-composition roster",arm=r["arm"],rss_kib=r["rss_peak_kib"],
                               estimated_working_bytes=r["max_work_array_bytes"],note="Historical peak; distinct from tracked allocations"))
    table(T/"P409_Memory_Analysis.csv",memory)
    bounds=[]
    for label,cap in (("cap",100),("budget3000",3000),("hard",15000),("budget20000",20000)):
        p=OUT/"raw"/("limit_"+label)/"batch.json"
        if not p.exists():
            continue
        for j in read(JOB/"boundary_jobs.json"):
            a,b=(rec("limit_"+label,j,label+"_"+m) for m in ("serial","original"))
            exact=exact_pair(a,b)
            for method,r in zip(("D01","B3"),(a,b)):
                for si,opt in enumerate(r["optimizer"]):
                    count=opt[PHYSICAL]
                    contract=(count<=cap and opt.get("rejected_complete_fg",0)>=0 and opt.get("failure") is None)
                    bounds.append(dict(case=j["id"],method=method,protocol="Strict",budget=cap,physical=count,
                                       remaining=cap-count,gradient_requests=opt["gradient_requests"],
                                       incomplete_requests_rejected=opt["rejected_complete_fg"],task=opt["task"],
                                       geometry_status=r["status"],accepted_cif=bool(r["result"].get("cif")),
                                       perturbation_evaluations=opt["perturbation_evaluations"],
                                       failed_evaluations=opt["failed_evaluations"],
                                       x_sha=opt["x_end_sha"],objective=opt["f_end"],trajectory=opt["trace_sha"],
                                       cif_sha=r["cif_sha"],wall_s=r["wall_s"],exact=exact,
                                       physical_budget_ok=contract,solver=si))
    historical_witness=P406/"P403_physical_evaluation_budget/P403_Native_Stop_Semantics.csv"
    for r in csvrows(historical_witness):
        if r.get("arm") in ("native_serial","native_original","native_ordered"):
            bounds.append(dict(protocol="Native historical witness",method=r["arm"],physical=r.get("physical_scalar_evaluations"),
                               budget=None,task=r.get("tasks"),note="Native maxfun setting 15000; independent historical witness"))
    table(T/"P409_Budget_Sensitivity.csv",bounds or [dict(status="NOT_RUN")])
    return len(raw),len(bounds),len(profile)

if __name__=="__main__":
    print(main())
