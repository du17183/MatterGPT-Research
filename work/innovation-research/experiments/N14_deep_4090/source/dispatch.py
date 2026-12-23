"""CPU lanes are on distinct physical cores, each requested arm runs once."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import json
import os
from pathlib import Path
import subprocess
import time

p=argparse.ArgumentParser()
p.add_argument("lab",type=Path)
p.add_argument("mode")
p.add_argument("queue",type=Path)
p.add_argument("arms",nargs="+")
p.add_argument("--start",type=int,default=0)
p.add_argument("--cap",type=int,default=9999)
p.add_argument("--cores",default="0,2,4,6,8,10")
o=p.parse_args()
q=json.loads(o.queue.read_text())
root=o.lab/o.mode
root.mkdir(parents=True,exist_ok=True)
cores=[int(n) for n in o.cores.split(",")]
ids=list(range(o.start,min(o.start+o.cap,len(q))))
jobs=[ids[k::len(cores)] for k in range(len(cores))]
worker=o.lab/"source/run_worker.sh"
env=dict(os.environ,P96_EXTERNAL_FALLBACK="1")
def lane(pair):
    core, chunk=pair
    for idx in chunk:
        for order in range(len(o.arms)):
            arm=o.arms[(order+idx)%len(o.arms)]
            name=f"c{idx:03d}-{arm}"
            folder=root/name
            receipt=folder/"receipt.json"
            clock=root/f"{name}.time"
            if receipt.is_file() and clock.is_file():
                continue
            if folder.is_dir():
                folder.rename(root/f"{name}.incomplete_{time.monotonic_ns()}")
            cmd=["taskset","-c",str(core),"/usr/bin/time","-o",str(clock),"-f","%e,%U,%S,%x",
                 "timeout","125","bash",str(worker),str(o.queue),str(folder),arm,str(idx)]
            with (root/f"{name}.log").open("w") as log:
                result=subprocess.run(cmd,env=env,stdout=log,stderr=subprocess.STDOUT,check=False)
            print(name,result.returncode,flush=True)
with ThreadPoolExecutor(len(cores)) as pool:
    list(pool.map(lane,zip(cores,jobs)))
