"""CIF delivery scheduling replay with measured task durations and held-out predictions."""
import csv
from collections import Counter, defaultdict
import heapq
import json
from pathlib import Path
import sys

import numpy as np


def load(path):
    return json.loads(path.read_bytes())


def case_input(root):
    run=load(root/"runtime.json")
    start=run["start"]
    jobs=[]
    tails={}
    counts={}
    for folder in sorted(root.glob("pool_*")):
        started=load(folder/"generation_runtime.json")["end"]-start
        pool=folder.name
        evals=load(folder/"evaluation_runtime.json")
        # A serialized whole-pool evaluator owns each eval until D4 returns.
        tails[pool]=evals["end"]-min(evals[p]["start"] for p in ("p0","alignn"))
        pools=load(folder/"pipeline_result.json")["pools"]
        counts[pool]=sum(x["unique_reasonable"] for x in pools)
        for i,r in enumerate(load(folder/"queue.json")):
            d=load(folder/f"draw-{i:03d}.runtime.json")
            words=r["slices"].split()
            n=next((j for j,x in enumerate(words) if x.isdecimal()),len(words))
            chemistry=r["target_composition"]
            jobs.append(dict(pool=pool,ready=started,index=i,duration=d["end"]-d["start"],
                             usable=d["outcome"]=="UNIQUE_CIF",length=len(words),prefix=n,chemistry=chemistry))
    return jobs,tails,counts,run["end"]-start


def features(job):
    return [1.,job["ready"]/15,job["length"]/150,job["prefix"]/25,job["length"]**2/22_500]


def forecast(train):
    x=np.array([features(j) for j in train if j["usable"]])
    y=np.array([np.log(max(j["duration"],1e-3)) for j in train if j["usable"]])
    return np.linalg.solve(x.T@x+.5*np.eye(x.shape[1]),x.T@y)


def replay(source,tails,counts,policy,coefficients):
    jobs=sorted(source,key=lambda x:(x["ready"],x["pool"],x["index"]))
    total=Counter(j["pool"] for j in jobs)
    complete=Counter()
    pending=[]
    active=[]
    last={}
    finished={}
    pos=0
    time=0.
    borrowed_cpu_s=0.
    hits=0
    while pos<len(jobs) or pending or active:
        while pos<len(jobs) and jobs[pos]["ready"]<=time:
            pending.append(jobs[pos])
            pos+=1
        while active and active[0][0]<=time:
            end,core,job=heapq.heappop(active)
            complete[job["pool"]]+=1
            last[core]=job["chemistry"]
            if complete[job["pool"]]==total[job["pool"]]:
                finished[job["pool"]]=end
        cores=5 if policy=="borrow_eval_before_first_pool" and not finished else 4
        occupied={row[1] for row in active}
        for core in range(cores):
            if core in occupied or not pending:
                continue
            if policy=="family_affinity":
                ix=next((i for i,j in enumerate(pending) if last.get(core)==j["chemistry"]),0)
            elif policy=="heft_held_block":
                ix=max(range(len(pending)),key=lambda i:np.exp(features(pending[i])@coefficients)+tails[pending[i]["pool"]])
            elif policy=="oracle_remaining":
                ix=max(range(len(pending)),key=lambda i:pending[i]["duration"]+tails[pending[i]["pool"]])
            else:
                ix=0
            job=pending.pop(ix)
            hits+=int(last.get(core)==job["chemistry"])
            if core==4:
                borrowed_cpu_s+=job["duration"]
            heapq.heappush(active,(time+job["duration"],core,job))
        deadlines=[]
        if active:
            deadlines.append(active[0][0])
        if pos<len(jobs):
            deadlines.append(jobs[pos]["ready"])
        if deadlines:
            time=min(deadlines)
    ended={}
    eval_end=0.
    for p,t in sorted(finished.items(),key=lambda i:(i[1],i[0])):
        eval_end=max(eval_end,t)+tails[p]
        ended[p]=eval_end
    return dict(mode=policy,simulated_wall_s=eval_end,simulated_cifs_min=sum(counts.values())*60/eval_end,
                late_pool_delivered_s=max(ended.values()),same_family_consecutive=hits,
                borrowed_cpu_s_upper=borrowed_cpu_s,max_proxy_tail_s=max(tails.values()))


def main():
    raw=Path(sys.argv[1])/"raw"
    out=raw/"056-057-063-064-schedule"
    out.mkdir(exist_ok=True)
    runs={i:case_input(raw/f"052-live-{i}-warm") for i in range(1,4)}
    rows=[]
    for i,(jobs,tails,counts,wall) in runs.items():
        c=forecast([job for k,(j,_,_,_) in runs.items() if k!=i for job in j])
        for policy in ("fifo","family_affinity","heft_held_block","oracle_remaining","borrow_eval_before_first_pool"):
            rows.append(dict(block=i,observed_baseline_wall=wall,**replay(jobs,tails,counts,policy,c)))
    with (out/"schedule_modes.csv").open("w") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)
    (out/"scope.json").write_text(json.dumps(dict(blocks=len(runs),
        admitted="actual full pipeline logs, observed durations reused for pure discrete-event replay",
        prediction="leave-one-live-block-out linear ridge on log per-job cost",
        assumptions="core reuse/transfer cost ignored, no Pareto benefit claimed from hypothetical additional core; observed vs FIFO baseline gap retained",
        oracle="only an explicitly hindsight diagnostic using true service times"),indent=2)+"\n")


if __name__=="__main__":
    main()
