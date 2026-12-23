"""Advance only on signed preregistered control gates, using one warm worker pool."""
import os
from time import monotonic
from pathlib import Path
from p400_common import OUT,EX,read,put
from run400 import base,run,cpu_map
import analyze

def finish():
    cores=cpu_map(6)
    os.sched_setaffinity(0,{cores[-1]})
    start=monotonic()
    pool=base.Pool(OUT/"runtime/pool_next",cores[:-1],6)
    put(OUT/"manifests/resources_later.json",dict(cores=cores,boot_s=monotonic()-start,gpu_h=0))
    try:
        dev=read(OUT/"manifests/development.json")
        run(pool,"p402_micro_corrected",dev,("native_micro",),True)
        analyze.p402()
        if not read(OUT/"manifests/p402_gate.json")["passed"]:
            print("STOP P402 correctness gate",flush=True)
            return
        witness=read(EX/"P396_P400_final_second_contribution_validation/manifests/limit_jobs.json")
        run(pool,"p403_witness",witness,("native_serial","native_ordered","hard_serial","hard_ordered",
             "cap_serial","cap_ordered","edge_serial","edge_ordered","maxiter_serial","maxiter_ordered"),True)
        analyze.p403()
        if not read(OUT/"manifests/p403_gate.json")["passed"]:
            print("STOP P403 accounting gate",flush=True)
            return
        run(pool,"p404",dev,("native_ordered","native_k1","native_k2","native_k4",
            "native_k8","native_k16","native_k32","native_m512","native_m2048"))
        run(pool,"p404_alloc",dev[:8],("native_memprobe",))
        analyze.p404()
        choice=read(OUT/"manifests/p404_gate.json")["selected"]
        methods=["serial","numpy","unordered","original","ordered"]
        if choice:methods.append(choice)
        holdout=read(OUT/"manifests/independent.json")
        for mode in ("native","hard"):
            run(pool,f"p405_{mode}",holdout,tuple(f"{mode}_{x}" for x in methods))
        analyze.p405()
    finally:
        pool.close()

if __name__=="__main__":
    finish()
