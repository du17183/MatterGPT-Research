"""Crash-and-resume experiment using real frozen D4 calls and content-addressed receipts."""
from argparse import ArgumentParser
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from time import perf_counter


def hashfile(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def snapshot(base):
    return {str(f.relative_to(base)):hashfile(f) for f in sorted(base.rglob("*")) if f.is_file()}


def publish(path,value):
    buffer=path.with_suffix(".tmp")
    with buffer.open("w") as f:
        json.dump(value,f,indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    buffer.replace(path)
    descriptor=os.open(path.parent,os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def equivalent(p):
    receipt=json.loads(p.read_bytes())
    return [{k:v for k,v in row.items() if k!="delivered"} for row in receipt["pools"]]


def main():
    p=ArgumentParser()
    for x in ("source","output","recon","reference"):
        p.add_argument(x,type=Path)
    p.add_argument("--stop-after",type=int)
    a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    new=0
    events=[]
    ref=a.reference
    s=a.recon/"source/select_d4.py"
    up=ref/"local_runs/run-fetch-resumed/assets/SLICES-v4.0.2"
    script=ref/".rebuild_local/local-candidate-pool.py"
    code={str(s.name):hashfile(s),str(script.name):hashfile(script)}
    for existing in sorted(a.source.glob("pool_*")):
        root=a.output/existing.name
        root.mkdir(exist_ok=True)
        phase=root/"evaluation/work"
        original=existing/"evaluation/work"
        expected=snapshot(original)
        seal=root/"completed.json"
        if seal.exists():
            result=json.loads(seal.read_bytes())
            assert result["code"]==code and result["input"]==expected
            assert result["output"]==hashfile(root/"pipeline_result.json")
            assert snapshot(phase)==expected
            events.append(dict(pool=existing.name,decision="resumed_verified"))
            continue
        if phase.exists():
            raise RuntimeError("Partial uncommitted selection needs fresh staging")
        shutil.copytree(original,phase)
        start=perf_counter()
        with (root/"selection.log").open("x") as f:
            subprocess.run((sys.executable,"-B",s,script,up,root,"--select","3"),check=True,stdout=f,stderr=subprocess.STDOUT)
        reference=existing/"pipeline_result.json"
        output=root/"pipeline_result.json"
        assert equivalent(reference)==equivalent(output)
        publish(seal,dict(code=code,input=expected,output=hashfile(output),duration_s=perf_counter()-start))
        events.append(dict(pool=existing.name,decision="actual_D4_run"))
        new+=1
        if a.stop_after is not None and new==a.stop_after:
            publish(a.output/"interrupted.json",dict(stage="after verified commit, before next pool",events=events))
            os._exit(75)
    publish(a.output/"finished.json",dict(events=events,exact=True,actual_selected_pools=new,prior_commits_reused=len(events)-new))


if __name__=="__main__":
    main()
