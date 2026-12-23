"""Evaluate each durable independent generation arm on CPU. Never opens withheld cohorts."""
from pathlib import Path
import subprocess,sys,time
from core159 import ROOT,DATA,MAN,read,save

active={}
ran={}
t0=time.monotonic()
known=set()
fail={}
while True:
    for stage,p in list(active.items()):
        result=p.poll()
        if result is None:continue
        ran[stage]=dict(exit=result,finish_epoch=time.time())
        if result:fail[stage]=result
        del active[stage]
    allow=list(sorted(DATA.glob("screen*")))+list(sorted(DATA.glob("dev_*")))
    for x in allow:
        if len(active)>=4:break
        if x.name in known or not list(x.glob("*_receipt.json")):continue
        # The receipt is the generator's final checkpoint of completed raw capture.
        known.add(x.name)
        if (x/"per_target_metrics.csv").exists():
            ran[x.name]=dict(exit=0,evidence="previous completed CPU result")
            continue
        active[x.name]=subprocess.Popen(["bash","src/evaluate_stage.sh",x.name],cwd=ROOT)
        print("CPU",x.name,flush=True)
    done=(MAN/"screen_generation_closed.json").exists()
    remaining=any(x.name not in known and bool(list(x.glob("*_receipt.json"))) for x in allow)
    if done and not active and not remaining:break
    if time.monotonic()-t0>=6600:raise TimeoutError("CPU quality processing ceiling reached")
    time.sleep(2)
save(MAN/"cpu_quality_delivery.json",dict(stages=ran,failed=fail,status="PASS" if not fail else "PARTIAL"))
print("CPU delivered",len(ran),"failed",fail,flush=True)
