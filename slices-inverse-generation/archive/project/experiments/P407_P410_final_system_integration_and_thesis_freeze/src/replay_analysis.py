"""Resource-lane replay; archival speeds are amortized, not measured live."""
from collections import defaultdict
from heapq import heapify, heappop, heappush
from pathlib import Path
from statistics import mean
from p400_common import csvrows, key, read

CONFIGS=(("A0","C0","native_serial"),("A1","C2","native_serial"),
         ("A2","C0","native_original"),("A3","C2","native_original"))

def historical_costs(stage):
    stage=Path(stage)/"data/test"
    timings=read(stage/"generation_receipt.json")["timings"]
    gen={(ckpt,decode):sum(x["sampling_seconds"] for x in timings
                          if x["seed"]==ckpt and x["decode"]==decode)/
                       sum(x["n"] for x in timings if x["seed"]==ckpt and x["decode"]==decode)
         for _,decode,_ in CONFIGS for ckpt in (9301,9302,9303)}
    per_pool={(x["target"],int(x["seed"]),x["decode"]): float(x["seconds"])
              for x in csvrows(stage/"selected_by_target_seed.csv") if x["selector"]=="D4"}
    receipts={name:read(stage/"evaluation/work"/name/"receipt.json") for name in ("alignn","p0")}
    receipts["metrics"] = read(stage/"metric_receipt.json")
    return gen, per_pool, receipts

def property_cost(rec):
    if "elapsed_s" in rec:
        return float(rec["elapsed_s"]), "elapsed_s"
    for k in ("seconds","elapsed","wall_seconds","wall_s","elapsed_seconds"):
        if k in rec and isinstance(rec[k], (int,float)):
            return float(rec[k]),k
    return None,"unavailable"

def replay(jobs, outcomes, costs, cpus, fallback=0, *, ledger=None):
    gen, d4, properties=costs
    total_property_s=sum(s for item in properties.values() if (s:=property_cost(item)[0]) is not None)
    # Per-request service uses the full P116 6144 denominator to include failed/unevaluated rows.
    prop=total_property_s/6144.
    out=[]
    for config, decode, method in CONFIGS:
        groups=defaultdict(list)
        for job in jobs:
            if job["decode"]==decode:
                groups[(job["target"],job["ckpt"],job["sampling_seed"])].append(job)
        cpu=[0.]*cpus
        heapify(cpu)
        gpu=0.
        unresolved=[]
        stages=[]
        for (target,ckpt,sample),group in sorted(groups.items(),key=lambda cell:key(str(cell[0]))):
            assert len(group)==8
            gs=gen[ckpt,decode]*len(group)
            stages.append(("gpu",gpu,gpu+gs,gs))
            gpu+=gs
            times=[]
            core=0.
            for job in sorted(group,key=lambda x:x["draw"]):
                if job["eligible"]:
                    row=outcomes[job["id"]][method]
                    delay=row["wall_s"]
                    core+=row.get("cpu_s",delay)
                    start=max(gpu,heappop(cpu))
                    stages.append(("cpu",start,start+delay,row.get("cpu_s",delay)))
                    heappush(cpu,start+delay)
                    times.append(start+delay)
            ps=prop*len(group)
            ds=d4.get((target,ckpt,decode), fallback)
            unresolved.append((max(times,default=gpu),target,ckpt,core,gs,ps,ds))
        # Separate serial evaluator lane for pooled historical (amortized) service.
        evaluator=0.
        for ready,target,ckpt,core,gs,ps,ds in sorted(unresolved):
            started=max(evaluator,ready)
            evaluator=started+ps+ds
            stages.append(("archived_evaluation",started,evaluator,ps+ds))
            out.append(dict(arm=config,target=target,ckpt=ckpt,finish_s=evaluator,
                            reconstruct_cpu_s=core,generation_gpu_s=gs,proxy_service_s=ps,
                            d4_service_s=ds,backend=method))
        if ledger is not None:
            ledger[config]=stages
    return out
