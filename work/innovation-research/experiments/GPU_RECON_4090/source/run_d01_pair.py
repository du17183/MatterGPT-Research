"""Record paired D01 serial finite-difference and B3 on a small real development slice."""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
from time import perf_counter

p=argparse.ArgumentParser()
for name in ("baseline","runner","out"):
    p.add_argument(name,type=Path)
p.add_argument("--limit",type=int,default=4)
a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=False)
rows=[]
paths=[next(iter(sorted(pool.glob("draw-*/receipt.json"))),None) for pool in sorted(a.baseline.glob("pool_*"))]
jobs=[x for x in paths if x is not None][:a.limit]
for rep,file in enumerate(jobs):
    raw=json.loads(file.read_bytes())
    case=raw["case"]
    orig=raw["result"]
    index=int(file.parent.name.split("-")[-1])
    for arm in (("native","b3") if rep%2==0 else ("b3","native")):
        dest=a.out/f"{case}.{arm}"
        started=perf_counter()
        core=next(i for i in (10,12,14,8,6,4,2,0) if i in os.sched_getaffinity(0))
        with (a.out/f"{case}.{arm}.log").open("w") as log:
            proc=subprocess.run(("taskset","-c",str(core),a.runner,file.parent.parent/"queue.json",dest,arm,str(index)),
                             env=dict(os.environ,N14_PRE_RELAX="1"),stdout=log,stderr=subprocess.STDOUT,
                             timeout=180,check=False)
        rec=dict(case=case,method="D01_serial_fd" if arm=="native" else "B3_frozen",core=core,
                 process_s=perf_counter()-started,returncode=proc.returncode)
        if proc.returncode==0:
            r=json.loads((dest/"receipt.json").read_bytes())
            data=r["result"]
            rec.update(status=data["status"],p96_wall_s=data["wall_s"],
                       stage2_s=sum(v.get("stage2_wall_s",0) for v in r["stages"]),
                       objective=r["stages"][0]["f_end"] if r["stages"] else "",
                       matches_initial_b3_sha=bool(data["cif_sha256"] and data["cif_sha256"]==orig["cif_sha256"]),
                       native_draw_index=index)
        rows.append(rec)
    with (a.out/"d01_b3_pairs.csv").open("w") as stream:
        cw=csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        cw.writeheader()
        cw.writerows(rows)
