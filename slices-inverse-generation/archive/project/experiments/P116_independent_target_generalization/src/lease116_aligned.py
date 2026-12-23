"""One idle H20 and an exclusive bounded lease for P116 inference."""
from datetime import datetime,timezone
import os
from pathlib import Path
import socket
import subprocess
import sys
import time

from b2_guard import apps,query,terminate
from guard_continuation113 import read_apps,guarded_poll
from io111 import read,save

H=Path(__file__).resolve().parents[1]
M,L=H/"manifests",H/"logs"
stage=sys.argv[1]
assert stage in ("pilot","test") and read(M/"cpu_gate.json")["status"]=="PASS"
host=socket.gethostname().split(".")[0]
assert host in ("compute-1","compute-2")
budget=read(M/"experiment_lock.json")["new_gpu_caps"]
prior=read(H/"attempt_001/manifests/pilot_lease.json")["seconds"]
if stage=="pilot":
    cap=budget["pilot_seconds"]-prior
else:
    assert read(M/"pilot_gate.json")["status"]=="PASS"
    cap=budget["total_seconds"]-prior-read(M/"pilot_lease.json")["seconds"]
assert cap>30
out=M/f"{stage}_lease.json"
assert not out.exists()
devices=query()
before=apps()
eligible=[c for c in devices if "H20" in c["name"] and c["used_mib"]<=64 and c["utilization"]==0
          and all(x["uuid"]!=c["uuid"] for x in before)]
if not eligible:
    save(out,dict(status="BLOCKED",host=host,reason="no idle H20",acquired_gpu_h=0,devices=devices,compute_apps=before))
    raise SystemExit(1)
card=min(eligible,key=lambda c:(c["used_mib"],c["index"]))
uuid=card["uuid"]
assert not read_apps(uuid)
started=time.monotonic()
utc=datetime.now(timezone.utc).isoformat()
failure=None
with (L/f"{stage}_gpu.log").open("x") as log,(L/f"{stage}_guard.log").open("x",buffering=1) as events:
    child=subprocess.Popen([sys.executable,"-B","-u","src/run116_aligned.py",stage],cwd=H,stdout=log,stderr=subprocess.STDOUT,
        start_new_session=True,env=os.environ|{"CUDA_VISIBLE_DEVICES":uuid,"P116_UUID":uuid,"P116_HOST":host})
    try:
        while child.poll() is None:
            if time.monotonic()-started>=cap-16:
                failure="budget guard"
                break
            guarded_poll(child,uuid,started+cap,events)
            time.sleep(3)
    except (RuntimeError,ValueError,OSError,subprocess.SubprocessError) as exc:
        failure=repr(exc)
    finally:
        terminate(child)
try:
    after=read_apps(uuid)
    freed=not any(app["pid"]==child.pid for app in after)
except (RuntimeError,ValueError,OSError,subprocess.SubprocessError) as exc:
    after=[]
    freed=False
    failure=repr(exc)
elapsed=time.monotonic()-started
ok=not failure and child.returncode==0 and freed and elapsed<=cap
save(out,dict(status="PASS" if ok else "STOP",stage=stage,host=host,card=card,host_compute_apps_before=before,
     seconds=elapsed,gpu_h=elapsed/3600,cap_s=cap,reason=failure,released=freed,returncode=child.returncode,
     after=after,begin_utc=utc,end_utc=datetime.now(timezone.utc).isoformat()))
print(stage,ok,elapsed,card,flush=True)
raise SystemExit(not ok)
