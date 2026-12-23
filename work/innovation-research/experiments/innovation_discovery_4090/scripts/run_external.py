"""Run each locked composition's six arms sequentially on a dedicated CPU."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import os
import subprocess
import sys
import time

root, exp = map(Path,sys.argv[1:3])
queue=exp/"confirmation/external_geometry_queue.local.json"
roster=json.loads(queue.read_text())
assert len(roster)==32
arms=("b3","hard_b3","trf_jac","guarded","periodic","broyden")
cores=[0,2,4,6,8,10]
base=exp/"confirmation/p96"
base.mkdir(exist_ok=True)
env=dict(os.environ,MPLCONFIGDIR=str(exp/"environment/matplotlib"),P96_EXTERNAL_FALLBACK="1")
def lane(core_and_index):
    lane,core=core_and_index
    for i in range(lane,len(roster),len(cores)):
        for j in range(len(arms)):
            arm=arms[(j+i)%len(arms)]
            name=f"h{i:02d}-{arm}"
            out=base/name
            t=out.with_suffix(".time")
            lg=out.with_suffix(".log")
            if out.joinpath("receipt.json").is_file() and t.is_file():
                continue
            if out.exists():
                out.rename(out.with_name(name+f"-incomplete-{int(time.monotonic())}"))
            cmd=["taskset","-c",str(core),"/usr/bin/time","-o",str(t),"-f","%e,%U,%S,%x",
                 "timeout","125","bash",str(exp/"scripts/run_p96_local.sh"),str(root),str(queue),str(out),arm,str(i)]
            with lg.open("w") as handle:
                run=subprocess.run(cmd,env=env,stdout=handle,stderr=subprocess.STDOUT,check=False)
            print(name,run.returncode,flush=True)
with ThreadPoolExecutor(len(cores)) as pool:
    list(pool.map(lane,enumerate(cores)))
