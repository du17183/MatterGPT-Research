"""Real isolated P96 workers and paired stage-gated batch driver."""
from collections import deque
from pathlib import Path
from queue import Empty
from time import monotonic,sleep
import os, sys

import P382_Online_Scheduler as base
from P382_Resource_Allocator import cpu_map
from p400_common import OUT, key, read, put

base.STAGED=OUT/"src/staged400.py"
ARM_P396=("legacy_native","legacy_ordered","native_serial","native_ordered","hard_serial","hard_ordered","cap_serial","cap_ordered")
ARM_P397=("native_serial","native_numpy","native_reverse","native_ordered","native_tiled",
          "hard_serial","hard_numpy","hard_reverse","hard_ordered","hard_tiled")


def run(pool, name, jobs, arms, verbose=False):
    root=OUT/"raw"/name
    root.mkdir()
    task=deque()
    for job in sorted(jobs,key=lambda x:key(x["id"]+name)):
        variants=job.get("arms",arms)
        for arm in sorted(variants,key=lambda x:key(job["id"]+x)):
            task.append((job,arm))
    workers=list(pool.workers)
    active={}
    count,total=0,len(task)
    start=monotonic()
    while task or active:
        for worker in workers:
            if not task or worker in active:continue
            j,arm=task.popleft()
            dest=root/key(j["id"])/arm
            dest.mkdir(parents=True)
            worker.send(dict(case_id=j["id"],raw=j["raw"],seed=j["seed"],index=j.get("index",0),eligible=j["eligible"],
                     arm=arm,folder=str(dest),order=count,staged=False,verbose=verbose,batch_policy="ordered_c"))
            active[worker]=(j,arm,dest,monotonic())
        if not active:
            if task:raise RuntimeError("P96 workers exhausted")
            continue
        try:w,e=pool.queue.get(timeout=.1)
        except Empty:w=e=None
        if w in active and e["event"] in ("done","eof"):
            j,arm,where,t=active.pop(w)
            if e["event"]=="eof":
                workers.remove(w)
                put(where/"receipt.json",dict(case=j["id"],arm=arm,status="WORKER_DIED",optimizer=[],
                                             result={},cif=None,cif_sha=None,wall_s=monotonic()-t))
            count+=1
            if count==total or count%24==0:print(name,count,total,round(monotonic()-start,3),flush=True)
        for w,(j,arm,where,t) in list(active.items()):
            if monotonic()-t>94:
                w.terminate()
                workers.remove(w)
                active.pop(w)
                put(where/"receipt.json",dict(case=j["id"],arm=arm,status="TIMEOUT",optimizer=[],
                                             result={},cif=None,cif_sha=None,wall_s=monotonic()-t))
                count+=1
    put(root/"batch.json",dict(n=count,wall_s=monotonic()-start,cpu_cores=pool.cores,gpu_h=0))


def main():
    mode=sys.argv[1]
    cores=cpu_map(6)
    os.sched_setaffinity(0,{cores[-1]})
    st=monotonic()
    pool=base.Pool(OUT/"runtime"/f"workers_{mode}",cores[:-1],6)
    try:
        put(OUT/"manifests"/f"resources_{mode}.json",dict(cpu=cores,startup_s=monotonic()-st,gpu_h=0))
        if mode=="B":
            run(pool,"p396",read(OUT/"manifests/limit_jobs.json"),ARM_P396,True)
            import check_p396
            if check_p396.main():
                run(pool,"p397",read(OUT/"manifests/p397_jobs.json"),ARM_P397)
        elif mode=="C":
            run(pool,"p398",read(OUT/"manifests/c_rebuild_jobs.json"),("legacy_native",))
        else:
            raise ValueError(mode)
    finally:
        pool.close()


if __name__=="__main__":
    main()
