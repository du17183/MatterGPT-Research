"""Isolated native topology call, using a historical authenticated NBF capture."""
import cProfile
import os
from pathlib import Path
import pstats
import sys
import tracemalloc

from common353 import A, EX, bench, csvout, read

def main():
    from slices.gfnff_helper import run_gfnff_helper
    old=EX/"P314_P337_p96_reconstruction_optimization/P314_p96_source_and_runtime_audit/profile/cases"
    requested=sorted(old.glob("d_slow*/inputs.json.gz"))
    collection=[]
    for path in requested:
        d=read(path)
        if "nbf" in d:
            collection.append((path,d["nbf"]))
    p,nbf=sorted(collection,key=lambda z:int(z[1].splitlines()[0]))[len(collection)//2]
    os.chdir(A)
    if len(sys.argv)>1 and sys.argv[1]=="trace_once":
        run_gfnff_helper(nbf)
        print(p)
        return
    timings=[]
    for label,(p,nbf) in zip(("small","median","large"),[collection[0],(p,nbf),max(collection,key=lambda z:int(z[1].splitlines()[0]))]):
        result,ns=bench(run_gfnff_helper,nbf)
        pr=cProfile.Profile()
        pr.enable()
        pr.runcall(run_gfnff_helper,nbf)
        pr.disable()
        with (A/f"native_{label}_cprofile.txt").open("w") as h:
            pstats.Stats(pr,stream=h).sort_stats("cumulative").print_stats(35)
        tracemalloc.start()
        old_mem=tracemalloc.take_snapshot()
        run_gfnff_helper(nbf)
        _,peak=tracemalloc.get_traced_memory()
        hot_mem=tracemalloc.take_snapshot()
        tracemalloc.stop()
        count=sum(max(x.count_diff,0) for x in hot_mem.compare_to(old_mem,"filename"))
        timings.append(dict(case_id=p.parent.name,stratum=label,nbf_atoms=int(nbf.splitlines()[0]),
             phase_median_ns=ns,python_peak_tracemalloc_B=peak,python_net_allocation_positive_count=count,
             bond_terms=len(result["blist"]),angle_terms=len(result["alist"])))
    csvout(A/"native_memory_micro.csv",timings)

if __name__=="__main__":main()
