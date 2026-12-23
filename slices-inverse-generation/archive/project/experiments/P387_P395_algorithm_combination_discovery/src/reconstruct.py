"""Real paired D01 and D01+B P96 using the unchanged P370 worker."""
from collections import deque
from pathlib import Path
from queue import Empty
from time import monotonic
import argparse
import os

from P382_Online_Scheduler import Pool
from P382_Resource_Allocator import cpu_map
from shared import OUT, P386, key, put, read, sha


def run(pool, jobs, name):
    root=OUT/"raw"/name
    root.mkdir()
    pending=deque()
    for x in sorted(jobs,key=lambda y:key(y["id"])):
        for arm in sorted(("B1","B6"),key=lambda z:key(x["id"]+z)):
            folder=root/key(x["id"])/arm
            pending.append((x,arm,folder))
    live=list(pool.workers)
    active={}
    seen=0
    started=monotonic()
    while pending or active:
        for w in live:
            if not pending or w in active:continue
            x,arm,folder=pending.popleft()
            folder.mkdir(parents=True,exist_ok=False)
            if not x["eligible"]:
                put(folder/"receipt.json",dict(case=x["id"],status="EOS_MISSING",result={},optimizer=[],wall_s=0,
                                              cpu_s=0,cif=None,cif_sha=None))
                seen+=1
                continue
            w.send(dict(case_id=x["id"],raw=x["raw"],seed=x["seed"],index=0,folder=str(folder),
                        arm=arm,batch_policy="ordered_c",order=seen,staged=False))
            active[w]=(x,arm,folder,monotonic())
        current=monotonic()
        try:
            w,evt=pool.queue.get(timeout=.10) if active else pool.queue.get_nowait()
        except Empty:
            w=evt=None
        if w in active and evt["event"] in ("done","eof"):
            x,arm,d,t0=active.pop(w)
            if evt["event"]=="eof":
                live.remove(w)
                put(d/"receipt.json",dict(case=x["id"],status="WORKER_DIED",result={},optimizer=[],
                                          wall_s=monotonic()-t0,cif=None,cif_sha=None))
            seen+=1
            if seen%16==0:
                print(name,seen,len(jobs)*2,round(monotonic()-started,2),flush=True)
        for w,(x,arm,d,t0) in list(active.items()):
            if current-t0>94:
                w.terminate()
                live.remove(w)
                active.pop(w)
                seen+=1
                if not (d/"receipt.json").exists():
                    put(d/"receipt.json",dict(case=x["id"],status="TIMEOUT",result={},optimizer=[],
                                              wall_s=current-t0,cif=None,cif_sha=None))
        if not live and pending:
            raise RuntimeError("No live P96 worker")
    put(root/"batch_receipt.json",dict(total=seen,wall_s=monotonic()-started,gpu_h=0,lane_cores=pool.cores,
                                     native_watchdog_s=94))
    print(name,"completed",seen,flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("phases", nargs="+")
    args=parser.parse_args()
    start=monotonic()
    lock=read(P386/"manifests/execution_source_lock.json")
    assert all(sha(n)==h for n,h in lock.items())
    cores=cpu_map(6)
    os.sched_setaffinity(0,{cores[-1]})
    spec={"cores":cores[:-1],"coordinator":cores[-1],"gpu_h":0}
    put(OUT/"manifests"/("cpu_"+args.phases[0]+".json"),spec)
    pool=Pool(OUT/"runtime"/("workers_"+args.phases[0]),cores[:-1],6)
    try:
        put(OUT/"manifests"/("boot_"+args.phases[0]+".json"),dict(seconds=monotonic()-start))
        for tag in args.phases:
            run(pool, read(OUT/"manifests"/f"{tag}_jobs.json"),tag)
    finally:
        pool.close()


if __name__=="__main__":
    main()
