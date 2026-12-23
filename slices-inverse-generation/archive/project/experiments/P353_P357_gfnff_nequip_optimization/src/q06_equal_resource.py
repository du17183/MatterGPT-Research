"""Resource-matched real GFN experiments with paired workload and two fixed CPU cores."""
import ctypes
from hashlib import sha256
import json
import multiprocessing as mp
import os
from pathlib import Path
from random import Random
from time import perf_counter,process_time
import traceback

from common353 import A,D,PROJECT,ROOT,captured,csvout,put,read
from slices.gfnff_helper import parse_nbf_text
from gfn_pilots import abi
from pilot_gfn import full_signature

def worker(inputs,cpus,threads,go,pipe):
    try:
        os.sched_setaffinity(0,cpus)
        lib=next((PROJECT/"repositories/SLICES-v4.0.2/src/slices/_vendor/gfnff.libs").glob("libgomp-*"))
        gomp=ctypes.CDLL(str(lib))
        gomp.omp_set_num_threads.argtypes=[ctypes.c_int]
        gomp.omp_set_num_threads(threads)
        triples=[(cid,*parse_nbf_text(raw)) for cid,raw in inputs]
        pipe.send(("ready",sorted(os.sched_getaffinity(0))))
        if not go.wait(90):raise TimeoutError("Parent did not release barrier")
        info=[]
        for cid,z,nb in triples:
            t=perf_counter();c=process_time()
            result=abi(z,nb)
            elapsed=perf_counter()-t;cpu=process_time()-c
            info.append(dict(case_id=cid,threads=threads,wall_s=elapsed,cpu_s=cpu,
                signature=sha256(b"".join(full_signature(result))).hexdigest()))
        pipe.send(("done",info))
    except Exception as exc:
        pipe.send(("error",repr(exc)+"\n"+traceback.format_exc()))
    finally:pipe.close()

def cpu_pair():
    seen={}
    for i in sorted(os.sched_getaffinity(0)):
        p=Path(f"/sys/devices/system/cpu/cpu{i}/topology")
        socket=(p/"physical_package_id").read_text().strip()
        core=(p/"core_id").read_text().strip()
        seen.setdefault((socket,core),i)
    for (s,c),i in seen.items():
        for (t,d),j in seen.items():
            if s==t and c!=d:return i,j
    raise RuntimeError("No two accessible physical cores within one socket")

def launch(inputs,cores,layout):
    context=mp.get_context("fork")
    gate=context.Event()
    procs=[]
    start=perf_counter()
    if layout=="2x1":
        jobs=[([i],{part},1) for i,part in zip(inputs,cores,strict=True)]
    else:jobs=[(inputs,set(cores),2)]
    try:
        for ts,mask,n in jobs:
            parent,child=context.Pipe(duplex=False)
            p=context.Process(target=worker,args=(ts,mask,n,gate,child))
            p.start();child.close()
            procs.append((p,parent))
        for p,parent in procs:
            if not parent.poll(90):raise TimeoutError("Worker prepare timeout")
            tag,msg=parent.recv()
            if tag!="ready":raise RuntimeError(msg)
        ready=perf_counter();gate.set()
        trials=[]
        for p,parent in procs:
            if not parent.poll(max(0.,90-(perf_counter()-ready))):raise TimeoutError("Native GFN workload timeout")
            tag,msg=parent.recv()
            if tag!="done":raise RuntimeError(msg)
            trials+=msg
        runtime=perf_counter()-ready
        return dict(status="PASS",wall_s=runtime,prepare_s=ready-start,total_cpu_s=sum(r["cpu_s"] for r in trials),jobs=trials)
    except Exception as exc:return dict(status="FAIL",wall_s=perf_counter()-start,error=repr(exc),jobs=[])
    finally:
        for p,parent in procs:
            parent.close()
            p.join(timeout=2)
            if p.is_alive():
                p.terminate()
                p.join()

def main():
    os.chdir(D)
    pairs=read(ROOT/"manifests/p356_q06_cpu_pairs.json")
    captured_inputs={r["case_id"]:t["nbf"] for r,t in captured("nbf")}
    cores=cpu_pair()
    data=[]
    for pair in pairs:
        inputs=[(i,captured_inputs[i]) for i in pair["ids"]]
        for mode in pair["order"]:
            m=launch(inputs,cores,mode)
            data.append(dict(trial=pair["trial"],mode=mode,cpus=list(cores),**m))
            print(data[-1],flush=True)
            put(D/"q06_equal_cores.json",json.dumps(data,indent=2))
    csvout(D/"q06_equal_cores.csv",[{k:v for k,v in r.items() if k!="jobs"} | {"job_outputs":len(r["jobs"])} for r in data])
if __name__=="__main__":main()
