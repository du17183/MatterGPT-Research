"""Stop only this run's SCF controller on the sealed cost rule."""
import csv
import json
import os
from pathlib import Path
import signal
from time import time

H=Path(__file__).resolve().parents[1]
D=H/"dft"
with (D/"dft_plan.csv").open() as f:
    plan=list(csv.DictReader(f))
fixed=[p for p in plan if p["preset"]=="L0"]
assert len(fixed)==2 and len({r["pair"] for r in fixed})==1
rates=[]
measured=[]
for row in fixed:
    root=D/"calculations/SCF"/(row["id"]+"_L0")
    x=json.loads((root/"status.json").read_text())
    assert x["pass_execution"] and x["returncode"]==0
    measured.append(dict(id=row["id"],preset="L0",wall_s=x["wall_s"],cpu_core_h=x["cpu_core_h"],job=str(root.relative_to(H))))
    rates.append(x["wall_s"]/float(row["work"]))
remaining=sum(float(p["work"]) for p in plan if p["preset"]!="L0")
estimated=min(rates)*remaining*1.35
assert estimated>=10800,estimated
assert not (H/"manifests/dft_decision.json").exists()
matches=[]
for p in Path("/proc").iterdir():
    if not p.name.isdecimal():
        continue
    try:
        argv=(p/"cmdline").read_bytes().split(b"\0")
        if len(argv)!=5 or argv[1:4]!=[b"-B",b"-u",b"src/dft117.py"]:
            continue
        if (p/"cwd").resolve()==H:
            matches.append(int(p.name))
    except (OSError,RuntimeError):
        continue
assert len(matches)==1,matches
process,=matches
out=dict(reason="MEASURED_COST_EARLY_STOP",pid=process,cutoff_s=5400,decision_factor=2,
         time_epoch=time(),L0_complete=measured,remaining_work=remaining,estimated_remaining_s=estimated,
         min_observed_seconds_per_unit=min(rates),headroom=1.35)
p=H/"manifests/dft_resource_stop.json"
with p.open("x") as f:
    json.dump(out,f,indent=2)
    f.write("\n")
os.kill(process,signal.SIGINT)
print(json.dumps(out),flush=True)
