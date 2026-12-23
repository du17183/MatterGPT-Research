"""Execute the frozen P96 task set with real worker continuation scheduling."""
import argparse
from collections import Counter
import os
from pathlib import Path
import random
import sys

from common_s01 import OUT,EX,PROJECT,P370,MAN,dump,read,sha,csvwrite

sys.path.insert(0,str(OUT/"P382_scheduler_implementation"))
from P382_Online_Scheduler import Pool
from P382_Resource_Allocator import cpu_map

BASE=OUT/"P383_real_async_benchmark"
ABL=OUT/"P384_resource_ablation"
ARMS=[f"B{i}" for i in range(8)]


def ordered(names,tape):
    a=list(tape)
    if names=="random":
        random.Random(38107).shuffle(a)
    if names=="small_first":
        a.sort(key=lambda x:(x["n"],x["case_id"]))
    if names=="alternating":
        a.sort(key=lambda x:x["history_wall"])
        a=[a.pop(-1 if i%2==0 else 0) for i in range(len(a))]
    if names=="resource_mix":
        a.sort(key=lambda x:(-x["m"],x["rank"],x["case_id"]))
    return a


def verify_frozen(plan,result):
    o={}
    for r in result["actual_results"]:
        job=next(v for v in plan if v["case_id"]==r["case"])
        source=read(Path(job["source"]))
        newer=read(Path(r["receipt"]))
        k=("x0_sha","x_end_sha","target_sha","bounds_sha","f_end","warnflag","nit","task","nfev")
        strict=lambda d:[{q:z.get(q) for q in k} for z in d.get("optimizer",[])]
        o[r["case"]]=dict(status=source["status"]==newer["status"],
            graph=source.get("result",{}).get("graph_cert_sha256")==newer.get("result",{}).get("graph_cert_sha256"),
            cif=source.get("cif_sha")==newer.get("cif_sha"),
            forces=source.get("native_forces")==newer.get("native_forces"),
            solver=strict(source)==strict(newer))
    return o


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("part",choices=("warm","ablation","cold"))
    a=cli.parse_args()
    plan=read(MAN/"benchmark_roster.json")
    if a.part=="warm":
        cores=cpu_map(6)
        os.sched_setaffinity(0,{cores[-1]})
        dump(MAN/"cpu_map.json",dict(active_slots=cores[:-1],coordinator_hint=cores[-1],processes=6,thread_environment={
            k:os.environ.get(k) for k in ("OMP_NUM_THREADS","OMP_THREAD_LIMIT","MKL_NUM_THREADS","OPENBLAS_NUM_THREADS","CUDA_VISIBLE_DEVICES")}))
        files=(P370/"src/p96_worker.py",EX/"P96_component_aware_backend_repair/src/reconstruction_backend.py",
               PROJECT/"repositories/SLICES-v4.0.2/src/slices/core.py",PROJECT/"scripts/evaluate.py",
               EX/"P348_P352_structure_aware_differentiation/src/derivatives.py",
               MAN/"benchmark_roster.json",MAN/"prereg.md",OUT/"src/staged_worker.py",OUT/"src/bench.py",
               OUT/"src/env.sh",*sorted((OUT/"P382_scheduler_implementation").glob("*.py")))
        dump(MAN/"execution_source_lock.json",{str(x):sha(x) for x in files})
        pool=Pool(BASE/"warm_pool",cores[:4],6)
        try:
            check=pool.run(plan,BASE/"correctness", "B0",cores[:4])
            match=verify_frozen(plan,check)
            dump(BASE/"frozen_correctness.json",match)
            csvwrite(BASE/"frozen_correctness.csv",[dict(case=k,**v) for k,v in match.items()])
            if not all(all(v.values()) for v in match.values()):
                raise RuntimeError("Frozen B6 correctness gate failed")
            for o in ("original","random","small_first","alternating","resource_mix"):
                arms=list(ARMS)
                random.Random(381+sum(map(ord,o))).shuffle(arms)
                for policy in arms:
                    pool.run(ordered(o,plan),BASE/f"warm__{o}__{policy}",policy,cores[:4])
        finally:
            pool.close()
    elif a.part=="ablation":
        assert all(all(v.values()) for v in read(BASE/"frozen_correctness.json").values())
        cores=read(MAN/"cpu_map.json")["active_slots"]
        pool=Pool(ABL/"warm_pool",cores[:4],6)
        try:
            tape=ordered("alternating",plan)
            policies=["B7",*[f"A{i}" for i in range(1,9)]]
            random.Random(384).shuffle(policies)
            for policy in policies:
                pool.run(tape,ABL/f"ablation__mixed__{policy}",policy,cores[:4])
            for n in (2,6):
                for policy in ("B5","B7"):
                    pool.run(tape,ABL/f"cpu__{n}__{policy}",policy,cores[:n])
            for policy in ("B1","B7"):
                pool.run(tape,ABL/f"memory__8GiB__{policy}",policy,cores[:4],mem_limit_gib=8)
            for group,d in (("small",sorted(plan,key=lambda r:r["n"])[:7]),
                            ("large",sorted(plan,key=lambda r:-r["n"])[:7]),
                            ("angle_proxy",sorted(plan,key=lambda r:-r["angle_proxy"])[:7]),
                            ("slow_fail",sorted(plan,key=lambda r:(r["stratum"]=="fast",-r["history_wall"]))[:8])):
                for policy in ("B5","B7"):
                    pool.run(d,ABL/f"workload__{group}__{policy}",policy,cores[:4])
        finally:pool.close()
    else:
        assert all(all(v.values()) for v in read(BASE/"frozen_correctness.json").values())
        cores=read(MAN/"cpu_map.json")["active_slots"][:4]
        order=list(ARMS);random.Random(383).shuffle(order)
        for policy in order:
            pool=Pool(BASE/f"cold_pool_{policy}",cores,6)
            try:
                pool.run(ordered("original",plan),BASE/f"cold__original__{policy}",policy,cores)
            finally:pool.close()


if __name__=="__main__":
    main()
