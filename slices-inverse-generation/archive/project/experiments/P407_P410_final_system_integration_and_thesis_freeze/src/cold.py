"""Compare process startup, first-request service, and same-session warm behavior."""
import os
from statistics import median
from time import monotonic
from campaign import ARMS, exact_pair, paired
from p400_common import OUT, key, put, read
from run400 import base

def load_receipt(label, job, arm):
    return read(OUT/"raw"/label/key(job["id"])/arm/"receipt.json")

def main():
    if not (OUT/"manifests/run_end.json").is_file():
        raise RuntimeError("Avoid overlapping the scored warm campaign")
    cores=read(OUT/"manifests/resources.json")["cores"]
    os.sched_setaffinity(0,{cores[-1]})
    roster=read(OUT/"manifests/robustness_jobs.json")
    job=sorted(roster,key=lambda row:key("cold|"+row["id"]))[0]
    targets=[next(row for row in roster if row["size_tertile"]==group) for group in (1,2,3)]
    profile=OUT/"reproduction/profile_sources"
    base.STAGED=profile/"staged400.py"
    os.environ["PYTHONPATH"]=str(profile)+os.pathsep+os.environ["PYTHONPATH"]
    rows=[]
    for i,arm in enumerate(ARMS):
        origin=monotonic()
        label=f"cold_{i}"
        pool=base.Pool(OUT/"runtime"/label,cores[:1],1)
        setup=monotonic()-origin
        print(label,"initialized",round(setup,3),flush=True)
        try:
            paired(pool,label,[job],(arm,))
            first_total=monotonic()-origin
            paired(pool,"same_session_warm_"+str(i),[job],(arm,))
            first=load_receipt(label,job,arm)
            warm=load_receipt("same_session_warm_"+str(i),job,arm)
            baseline=[]
            for rep in range(1,4):
                row=load_receipt("repeat"+str(rep),job,arm)
                baseline.append(row["wall_s"])
                assert exact_pair(row, first) and exact_pair(row,warm)
            rows.append(dict(case=job["id"],arm=arm,physical_cpu=cores[0],init_s=setup,first_wall_s=first["wall_s"],
                       first_plus_init_wall_s=first_total,same_instrumentation_warm_wall_s=warm["wall_s"],
                       stage2_first_s=sum(s["stage2_wall_s"] for s in first["optimizer"]),
                       stage2_warm_s=sum(s["stage2_wall_s"] for s in warm["optimizer"]),
                       campaign_warm_repeat_count=len(baseline),campaign_warm_median_s=median(baseline),
                       exact_math_with_main_campaign=True,cif_sha=first["cif_sha"]))
            if i==len(ARMS)-1:
                # Profile both paths in the same ready worker, independently of the scored warm repeats.
                paired(pool,"profile_extended",targets)
        finally:
            pool.close()
    put(OUT/"manifests/cold_results.json",rows)

if __name__=="__main__":
    main()
