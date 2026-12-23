"""Receipt-backed profiling and controlled discrete-event policy replay."""
from collections import Counter, defaultdict
from itertools import product
from statistics import median
from time import perf_counter
import heapq
from core173 import *
import numpy as np

FILE="P159S_End_to_End_Timing.csv"
RECEIPTS="S5_end_to_end_pipeline/P96_Worker_Job_Receipts.csv"

def elapsed(durations,workers,order):
    assert sorted(order)==list(range(len(durations)))
    ready=[(0.,i) for i in range(workers)]
    heapq.heapify(ready)
    end={}
    for index in order:
        stamp,w=heapq.heappop(ready)
        end[index]=stamp+durations[index]
        heapq.heappush(ready,(end[index],w))
    if not end:
        return 0.,[]
    return max(end.values()),[end[i] for i in range(len(durations))]


def two_stages(pairs):
    model=cpu=0.
    responses=[]
    for g,c in pairs:
        model+=g
        cpu=max(model,cpu)+c
        responses.append(cpu)
    return cpu,responses


def train_predict(rows):
    """Frozen simple comparison rule, deployable from already generated tokens."""
    values=defaultdict(list)
    for row in rows:
        values[row["atoms"]//4,min(row["tokens"]//40,9)].append(row["dt"])
    med={k:median(v) for k,v in values.items()}
    base=median(x["dt"] for x in rows)
    return lambda row:med.get((row["atoms"]//4,min(row["tokens"]//40,9)),base)


def run():
    t0=perf_counter()
    old_receipts=csv_rows(pinned(PS,RECEIPTS))
    blocks=[z for z in csv_rows(pinned(PS,FILE)) if z["mode"]=="cold_independent_batch"]
    assert len(blocks)==15
    sched=[]
    profiles=[]
    tasks=[]
    groups={}
    ledgers=[]
    for b in sorted(blocks,key=lambda z:(z["arm"],int(z["block"]))):
        arm,k=b["arm"],int(b["block"])
        path=f"data/e2e_split{k}_{arm}/generated.json"
        source=pinned(PS,path)
        raw={x["record_id"]:x for x in read(source)}
        assert len(raw)==int(b["requests"])==64
        old=[z for z in old_receipts if z["arm"]==arm and int(z["block"])==k]
        covered={z["row_id"] for z in old}
        assert len(covered)==len(old) and covered<=set(raw)
        endpoint_rel=f"data/e2e_split{k}_{arm}/evaluation/work/endpoint_records.json"
        endpoint_path=pinned(PS,endpoint_rel)
        endpoints={z["record_id"]:z["geometry"] for z in read(endpoint_path)}
        assert set(endpoints)==set(raw)
        for missing in sorted(set(raw)-covered):
            endpoint=endpoints[missing]
            assert raw[missing]["terminal"]=="TOKEN_LIMIT" and not endpoint["valid"]
            old.append(dict(row_id=missing,status=endpoint["status"],seconds="",
                            target=raw[missing]["target_id"],source=str(endpoint_path)))
        assert len(old)==64
        timings=[]
        for r in old:
            rr=raw[r["row_id"]]
            if not r["seconds"]:
                assert r["status"] in ("EMPTY_SUPPORT","NO_NATURAL_EOS","TOKEN_LIMIT","READOUT_FAILED",
                                        "EOS_MISSING","C2_EMPTY_SUPPORT","INVALID_DECODE","UNAVAILABLE",
                                        "NATIVE_REJECTED","INVALID_TOKEN_READOUT"),r["status"]
                stages="FIXED_SLOT_NO_TIMED_JOB"
            else:
                stages="TIMED_WORK"
                dt=float(r["seconds"])
                assert dt>=0
                timings.append(dict(id=r["row_id"],dt=dt,k=k,arm=arm,atoms=len(rr["atom_symbols"]),
                                    tokens=int(rr["logical_tokens"]),draw=rr["draw_index"]))
            ledgers.append(dict(arm=arm,block=k,record=r["row_id"],target=r["target"],preserved_status=r["status"],
                                accounted_as=stages,duration=r["seconds"],receipt=r["source"]))
        groups[arm,k]=timings
        dt=[z["dt"] for z in timings]
        n=int(b["workers"])
        g,c,wall=(float(b[x]) for x in ("decoder_wall","reconstruction_wall","wall"))
        p0,alignn,metrics=(float(b[x]) for x in ("P0_wall","ALIGNN_wall","metrics_wall"))
        post=wall-g
        timings_profile=dict(arm=arm,block=k,workers=n,outputs=64,timed_jobs=len(dt),
            GPU_decoder_control_s=g,CPU_reconstruction_wall_s=c,P0_wall_s=p0,ALIGNN_wall_s=alignn,
            E3_metrics_wall_s=metrics,D4_readout_s=float(b["d4_final_readout_wall"]),end_to_end_s=wall,
            GPU_trace_prefill_s=float(b["prefill_s"]),GPU_trace_suffix_s=float(b["suffix_s"]),
            P96_job_median_s=median(dt),P96_job_P95_s=float(np.quantile(dt,.95)),P96_job_max_s=max(dt),
            P96_worker_peak_util_UNAVAILABLE=None, per_request_end_to_end_UNAVAILABLE=None,
            stage_wait_seconds_UNAVAILABLE=None,
            min_possible_geometry_worker_s=max(max(dt),sum(dt)/n),
            no_gpu_critical_path_wall_s=post,qualified=int(b["qualified"]),
            waveform="CPU/gpu phase wall and worker receipt; not aligned crossover timestamps")
        profiles.append(timings_profile)
        tasks.extend(dt)
    for arm in sorted({z["arm"] for z in profiles}):
        batch=[z for z in profiles if z["arm"]==arm]
        start=[(x["GPU_decoder_control_s"],x["no_gpu_critical_path_wall_s"]) for x in batch]
        wall=sum(x["end_to_end_s"] for x in batch)
        overlap,ends=two_stages(start)
        lo=max(sum(g for g,_ in start),sum(c for _,c in start),max(g+c for g,c in start))
        assert lo<=overlap+1e-9 and overlap<=wall+1e-9
        row=dict(arm=arm,kind="batch_barrier",closed_wall_s=wall,sim_wall_s=overlap,
                 analytical_lower_s=lo,modeled_ordinary_overlap_throughput=wall/overlap-1,
                 best_possible_orthogonal_queues=wall/lo-1,n=5,qualified=sum(x["qualified"] for x in batch))
        sched.append(row)
    comp=[]
    for (arm,k),jobs in groups.items():
        if k<2:
            continue
        trained=train_predict([r for j in range(k) for r in groups[arm,j]])
        d=[x["dt"] for x in jobs]
        predictions=[trained(x) for x in jobs]
        ordering={
            "FIFO_as_recorded":list(range(len(d))),
            "size_LPT":sorted(range(len(d)),key=lambda i:-jobs[i]["atoms"]),
            "size_SPT":sorted(range(len(d)),key=lambda i:jobs[i]["atoms"]),
            "previous_block_cost_LPT":sorted(range(len(d)),key=lambda i:-predictions[i]),
            "previous_block_cost_SPT":sorted(range(len(d)),key=lambda i:predictions[i]),
            "service_oracle_LPT":sorted(range(len(d)),key=lambda i:-d[i]),
            "service_oracle_SPT":sorted(range(len(d)),key=lambda i:d[i]),
        }
        constrained={m:elapsed(d,16,v) for m,v in ordering.items()}
        bound=max(max(d),sum(d)/16.)
        ref=constrained["FIFO_as_recorded"][0]
        wall=next(x["end_to_end_s"] for x in profiles if x["arm"]==arm and x["block"]==k)
        for method,(c,ends) in constrained.items():
            assert c>=bound-1e-9
            comp.append(dict(arm=arm,block=k,method=method,resource_workers=16,
                requests=64,same_outcomes=True,timed_jobs=len(d),FIFO_worker_wall_s=ref,projected_worker_wall_s=c,
                projected_worker_p95_s=float(np.quantile(ends,.95)),ideal_geometry_lb_s=bound,
                max_replaceable_worker_wall_s=ref-bound,
                hypothetical_end_to_end_gain=(wall/(wall-ref+c)-1),
                hypothetical_end_to_end_ceiling=wall/(wall-ref+bound)-1,
                forecast_abs_mae_s=np.mean([abs(x-y) for x,y in zip(d,predictions)])))
    assert sum(1 for t in ledgers if t["accounted_as"]=="TIMED_WORK")==len(tasks)
    assert len(ledgers)==960
    # T02 no additional status-changing cancellations. Earliest guaranteed failures that
    # lack worker time are already represented as failures in the historical denominator.
    cancellations=Counter((r["preserved_status"],r["accounted_as"]) for r in ledgers)
    # Safety witnesses for DAG scheduler and censored tasks.
    assert two_stages([(2.,4.),(3.,3.)])==(9.,[6.,9.])
    assert elapsed([2.,1.,4.],2,[2,0,1])==(4.,[2.,3.,4.])
    table(T/"P169_Pipeline_Profiling.csv",profiles)
    table(T/"T01_Orthogonal_Stage_Replay.csv",sched)
    table(T/"T02_Request_Ownership_Ledger.csv",ledgers)
    table(T/"T03_Matched_Queue_Replay.csv",comp)
    totals={k:sum(x[k] for x in profiles) for k in ("end_to_end_s","GPU_decoder_control_s","CPU_reconstruction_wall_s","P0_wall_s","ALIGNN_wall_s","E3_metrics_wall_s","D4_readout_s","qualified")}
    result=dict(board=totals,profile_n=len(profiles),workers=16,timed=len(tasks),timed_sum=sum(tasks),candidates=960,
          cancellations=[dict(status=a,branch=b,n=c) for (a,b),c in cancellations.items()],
          batch_replay=sched,queue_comparisons=comp,cpu_wall=perf_counter()-t0)
    gt("timing",result)
    print({k:result[k] for k in ["board","timed","cancellations","batch_replay"]},flush=True)

if __name__=="__main__":
    assert_cpu()
    run()
