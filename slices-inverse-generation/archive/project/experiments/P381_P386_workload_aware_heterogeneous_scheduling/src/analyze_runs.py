"""Paired real-batch timings and frozen P96 semantic equivalence."""
import argparse
from collections import defaultdict,Counter
import json
from pathlib import Path
from statistics import median,mean

import numpy as np
from common_s01 import OUT,MAN,PR,csvwrite,read,sha,dump
P=OUT/"P383_real_async_benchmark"
A=OUT/"P384_resource_ablation"


def p95(x):
    return float(np.quantile(x,.95)) if x else None


def kernel_identity(rec):
    g=rec.get("result",{})
    nn=rec.get("native_forces",{})
    opt=[tuple(x.get(k) for k in ("x0_sha","x_end_sha","target_sha","bounds_sha","task","nfev","nit","f_end","warnflag")) for x in rec.get("optimizer",[])]
    return rec["status"], rec.get("cif_sha"),g.get("graph_cert_sha256"),nn,opt,(g.get("diagnostics") or {}).get("geometry")


def metric(path,baseline,compositions):
    b=read(path)
    result=b["actual_results"]
    traces=read(path.with_name("trace.json"))
    paired=[]
    dispatch_times=defaultdict(list)
    times_queued=defaultdict(list)
    waits=[]
    for e in traces:
        if e["kind"]=="dispatch":
            dispatch_times[e["case"],e["stage"]].append(e["t"])
        elif e["kind"]=="queue_enter":
            times_queued[e["case"],e["stage"]].append(e["t"])
    for k,v in dispatch_times.items():
        waits.extend(x-y for x,y in zip(v,times_queued[k]))
    for r in result:
        rec=read(Path(r["receipt"])) if r.get("receipt") else {"status":r["status"]}
        equal=kernel_identity(rec)==baseline[r["case"]]
        verified_hash=not r.get("cif") or sha(Path(r["cif"]))==r["cif_sha"]
        paired.append(dict(batch=path.parent.name,case=r["case"],status=r["status"],cif_sha256=r["cif_sha"],
            case_correct=equal,disk_sha_ok=verified_hash))
    uniq={compositions[r["case"]] for r in result if r["status"]=="UNIQUE_CIF"}
    count=Counter(x["status"] for x in result)
    successful=sum(x["status"]=="UNIQUE_CIF" for x in result)
    makespan=b["makespan_s"]
    mode,sample,method=path.parent.name.split("__")
    active=sum(x["active_s"] for x in result)
    slow=[r for r in result if compositions.get(r["case"]+".stratum")=="slow"]
    n=len(result)
    row=dict(split=mode, workload=sample,arm=method,tasks=n,completed=b["final_completed"],makespan_s=makespan,
        from_cold_s=makespan+b["cold_start_s"] if mode=="cold" else None,cold_start_s=b["cold_start_s"],
        reasonable=successful,reasonable_unique=len(uniq),full_cif_files=sum(bool(r.get("cif")) for r in result),
        plausible_unique_per_min=len(uniq)*60/makespan,cif_per_min=sum(bool(r["cif"]) for r in result)*60/makespan,
        p50_latency=median(x["latency_s"] for x in result),p95_latency=p95([x["latency_s"] for x in result]),
        p95_per_stage_wait=p95(waits),max_initial_wait=max(x.get("first_wait_s",0) for x in result),
        max_slow_wait=max((x.get("first_wait_s",0) for x in slow),default=0),
        slow_count=len(slow),slow_termination_rate=mean(x["status"] not in {"TIMEOUT","WORKER_DIED","INFRASTRUCTURE_NOT_EXECUTED"} for x in slow) if slow else None,
        failed=n-successful, failure_rate=(n-successful)/n, completion_rate=b["final_completed"]/n,
        timed_out=count["TIMEOUT"], timeout_rate=count["TIMEOUT"]/n, statuses=json.dumps(dict(count)),cpu_slots=len(b["cores"]),
        cores=json.dumps(b["cores"]),max_procs=b["configured_workers"],resident=b["peak_resident"],cpu_quota_core_h=makespan*len(b["cores"])/3600,
        cpu_slot_occupancy=active/(makespan*len(b["cores"])),worker_idle_core_s=max(0,makespan*len(b["cores"])-active),
        stage_active_wall_s=active,worker_cpu_s=sum(x["request_cpu_s"] or 0 for x in result),
        overhead_cpu_s=b["controller_cpu_s"],decision_s=b["decision_s"],rss_sum_kib=b["rss_peak_sum_kib"],
        assigned_core_s_per_plausible_cif=makespan*len(b["cores"])/len(uniq) if uniq else None,
        mem_gib=b["mem_limit_gib"],gpu_h=0,p95_gpu_idle="NA",peak_vram_bytes="NA",
        age_overrides=b["age_trigger_count"],resource_wait_polls=b["resource_wait_polls"],
        cif_semantics_pass=all(j["case_correct"] and j["disk_sha_ok"] for j in paired),directory=path.parent.name)
    return row,paired,traces


def compare(b,c,name,m):
    cases=sorted(set(b)&set(c))
    if not cases:
        return []
    a=np.array([b[k][m] for k in cases])
    z=np.array([c[k][m] for k in cases])
    lookup=np.random.default_rng(386).integers(0,len(cases),(20000,len(cases)))
    direction=-1 if m=="makespan_s" else 1
    effect=direction*(z[lookup].sum(1)/a[lookup].sum(1)-1)
    observed=direction*(z.sum()/a.sum()-1)
    lo,hi=np.quantile(effect,[.025,.975])
    return [dict(control=name,experiment="B7",metric=m,paired_batches=len(cases),effect=float(observed),
                 ci_low=float(lo),ci_high=float(hi),orders_better=int(np.count_nonzero(direction*(z-a)>0)),
                 scope="same task panel, order-paired descriptive",control_sum=float(a.sum()),experiment_sum=float(z.sum()),
                 center=median((direction*(z/a-1)).tolist()))]


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("--partial",action="store_true")
    args=cli.parse_args()
    roster=read(MAN/"benchmark_roster.json")
    base={r["case_id"]:kernel_identity(read(Path(r["source"]))) for r in roster}
    comp={r["case_id"]:r["composition"] for r in roster}|{r["case_id"]+".stratum":r["stratum"] for r in roster}
    assert len({r["composition"] for r in roster})==len(roster)
    out=[];quality=[];trace=[]
    for root in P,A:
        for path in sorted(root.glob("*__*/batch.json")):
            if path.stat().st_size==0:
                continue
            try:
                r,q,t=metric(path,base,comp)
            except json.JSONDecodeError:
                if args.partial:continue
                raise
            out.append(r);quality.extend(q)
            trace.extend(dict(batch=r["directory"],**e) for e in t)
    if not out:
        print("No finished performance batch");return
    totals=defaultdict(dict)
    for row in out:
        if row["split"]=="warm":
            totals[row["arm"]][row["workload"]]=row
    warm=[r for r in out if r["split"]=="warm"]
    if warm and len(totals)>1:
        best=min((k for k in totals if k!="B7"),key=lambda a:sum(x["makespan_s"] for x in totals[a].values())/len(totals[a]))
    else:best=None
    e=[]
    for method,batches in sorted(totals.items()):
        if method=="B7":continue
        for m in ("makespan_s","plausible_unique_per_min"):
            e.extend(compare(batches,totals.get("B7",{}),method,m))
    groups={"B0":"FIFO","B1":"Backpressure","B2":"SPT_LPT","B3":"SPT_LPT","B4":"SPT_LPT","B5":"SPT_LPT","B6":"Resource_Greedy","B7":"S01"}
    for label in set(groups.values()):
        rr=[r for r in out if groups.get(r["arm"])==label and r["split"] in ("cold","warm")]
        if rr:csvwrite(P/f"P383_{label}_Results.csv",rr)
    csvwrite(P/"P383_Scheduling_Trace.csv",trace)
    csvwrite(P/"P383_Makespan_Comparison.csv",[r for r in out if r["split"] in ("warm","cold")])
    csvwrite(P/"P383_Throughput_Comparison.csv",out)
    csvwrite(P/"P383_Resource_Utilization.csv",out)
    csvwrite(P/"same_frozen_results.csv",quality)
    if e:csvwrite(P/"paired_effects.csv",e)
    attempts=sorted((MAN/"resume_runs").glob("*/pending.json"))
    restarted=set(read(attempts[0])["warm"]) if attempts else set()
    sensitivity=[]
    for policy, control in sorted(totals.items()):
        if policy=="B7":
            continue
        s01=totals.get("B7",{})
        paired={k for k in set(control)&set(s01)
                if (control[k]["directory"] in restarted)==(s01[k]["directory"] in restarted)}
        for m in ("makespan_s","plausible_unique_per_min"):
            for row in compare({k:control[k] for k in paired},{k:s01[k] for k in paired},policy,m):
                sensitivity.append(row|dict(scope="same session only, descriptive",
                    orders="|".join(sorted(paired))))
    if sensitivity:
        csvwrite(OUT/"P386_SameSession_Sensitivity.csv",sensitivity)
    for cohort,name in (("ablation","Ablation_Results"),("cpu","CPU_Scaling"),("memory","Memory_Pressure"),("workload","Workload_Generalization"),("worker","Worker_Scaling")):
        rows=[r for r in out if r["split"]==cohort]
        if rows:csvwrite(A/f"P384_{name}.csv",rows)
    if any(r["split"] not in ("warm","cold") for r in out):
        csvwrite(A/"P384_Scheduler_Overhead.csv",[r for r in out if r["split"] not in ("warm","cold")])
    e0=next((r for r in e if r["control"]==best and r["metric"]=="makespan_s"),None)
    workloads=defaultdict(dict)
    for row in out:
        if row["split"]=="workload":workloads[row["workload"]][row["arm"]]=row
    higher=sum("B7" in x and "B5" in x and x["B7"]["makespan_s"]<x["B5"]["makespan_s"] for x in workloads.values())
    allow=bool(e0 and len(warm)==40 and e0["effect"]>=.05 and e0["ci_low"]>0 and higher>=2
               and all(row["cif_semantics_pass"] for row in out))
    dump(OUT/"P386_final_report/decision_inputs.json",dict(batches=len(out),by_split=dict(Counter(r["split"] for r in out)),
        fastest_comparator=best,comparison=e0,independent_candidate=allow,workload_positive=higher,
        whole_corpus_identical=all(r["cif_semantics_pass"] for r in out),warm_repeats=len(warm)))
    print("complete timings",Counter(r["split"] for r in out),"best",best,"effect",e0,"candidate",allow,flush=True)


if __name__=="__main__":
    main()
