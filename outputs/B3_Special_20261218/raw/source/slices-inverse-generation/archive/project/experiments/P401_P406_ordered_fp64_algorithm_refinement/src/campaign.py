from pathlib import Path
import os
import sys
from time import monotonic
from run400 import base,cpu_map,run
from p400_common import OUT,EX,read,put

def main():
    phase=sys.argv[1]
    cores=cpu_map(6)
    os.sched_setaffinity(0,{cores[-1]})
    origin=monotonic()
    pool=base.Pool(OUT/"runtime"/f"pool_{phase}",cores[:-1],6)
    put(OUT/"manifests"/f"resources_{phase}.json",dict(cores=cores,boot_s=monotonic()-origin,gpu_h=0))
    try:
        data=read(OUT/"manifests/development.json")
        if phase=="dev":
            run(pool,"p402",data,("native_serial","native_micro","native_reverse","native_shuffle",
                 "native_numpy","native_unordered","native_original","native_k4","native_k16"),True)
        elif phase=="budget":
            assert read(OUT/"manifests/p402_gate.json")["passed"]
            witness=read(EX/"P396_P400_final_second_contribution_validation/manifests/limit_jobs.json")
            run(pool,"p403_witness",witness,("native_serial","native_ordered","hard_serial","hard_ordered",
                 "cap_serial","cap_ordered","edge_serial","edge_ordered","maxiter_serial","maxiter_ordered"),True)
        elif phase=="performance":
            assert read(OUT/"manifests/p402_gate.json")["passed"]
            assert read(OUT/"manifests/p403_gate.json")["passed"]
            run(pool,"p404",data,("native_ordered","native_k1","native_k2","native_k4",
                "native_k8","native_k16","native_k32","native_m512","native_m2048"))
        elif phase=="confirmation":
            passed=read(OUT/"manifests/p404_gate.json")
            assert read(OUT/"manifests/p402_gate.json")["passed"] and read(OUT/"manifests/p403_gate.json")["passed"]
            data=read(OUT/"manifests/independent.json")
            tests=["serial","numpy","unordered","original","ordered"]
            if passed.get("selected"):tests.append(passed["selected"])
            for mode in ("native","hard"):
                run(pool,f"p405_{mode}",data,tuple(f"{mode}_{x}" for x in tests),False)
        else:raise ValueError(phase)
    finally:
        pool.close()

if __name__=="__main__":
    main()
