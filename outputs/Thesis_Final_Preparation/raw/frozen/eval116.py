"""Use the unchanged P115/P111 evaluators on P116 raw candidate files."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import sys
from io111 import read,save

H=Path(__file__).resolve().parents[1]
D=H/"data"
task,stage=sys.argv[1:]
assert os.environ["CUDA_VISIBLE_DEVICES"]==""
lease=read(H/"manifests"/f"{stage}_lease.json")
assert lease["status"]=="PASS" and lease["released"]
if task=="p96":
    import reconstruct111 as backend
    # Keep the known stable P115 worker concurrency for Pilot.
    count=4 if stage=="pilot" else 6
    original=backend.geometry110.ThreadPoolExecutor
    backend.geometry110.ThreadPoolExecutor=lambda max_workers:ThreadPoolExecutor(max_workers=min(count,max_workers))
    backend.D=D
    try:backend.main(stage)
    finally:backend.geometry110.ThreadPoolExecutor=original
    save(D/stage/"cpu_schedule.json",dict(p96_workers=count,original_per_structure_timeout_s=90,original_init_timeout_s=120))
elif task in ("p0","alignn"):
    import property111 as backend
    backend.D=D
    backend.main(stage,task)
elif task=="metrics":
    import metrics111 as backend
    backend.D=D
    backend.prepare(stage)
else:
    raise ValueError(task)
