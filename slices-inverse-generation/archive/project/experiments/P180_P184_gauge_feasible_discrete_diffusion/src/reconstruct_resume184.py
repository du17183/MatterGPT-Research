"""Reuse the frozen P96 worker and per-job contract with one persistent pool."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import monotonic
import hashlib
import json
import os
import subprocess
import sys
from tempfile import mkdtemp
from codec184 import ROOT, dump, sha
from guarded_cpu96 import GeometryDeadline
from replay95 import copies

P=ROOT/"P184_independent_generation"
H=P/"p96_shared_recovery"
WORKERS=16
ARMS=("B1","B2","B3","B4","B5","B6")


class ColdWarmup(GeometryDeadline):
    """Only Python/module cold-start envelope changes. Geometry call remains inherited."""
    def start(self):
        from evidence96 import cpu
        import guarded_cpu96
        cpu()
        began=monotonic()
        self.base.mkdir(parents=True,exist_ok=True)
        self.session=Path(mkdtemp(dir=self.base,prefix="lane_"))
        with (self.session/"worker.log").open("x") as log:
            self.process=subprocess.Popen(
                [sys.executable,"-u",guarded_cpu96.__file__,str(self.session),"cpu"],
                stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,
                text=True,start_new_session=True,cwd=self.session)
        if not self.await_file(self.session/"ready",began+420):
            self.stop()
            raise RuntimeError(f"cold import exceeded 420 seconds: {self.session}")
        print("worker_ready",self.session.name,monotonic()-began,flush=True)


def job_key(r):
    return hashlib.sha256(f"{r['reconstruction_seed']}|{r['slices']}".encode()).hexdigest()


def run():
    from pymatgen.core import Structure
    from collections import Counter
    import warnings
    warnings.filterwarnings("ignore",category=UserWarning,module="pymatgen")
    H.mkdir()
    copies()
    raw={}
    for arm in ARMS:
        source=P/f"{arm}_raw.jsonl"
        rows=[json.loads(line) for line in source.open()]
        assert len(rows)==512 and len({r["request"] for r in rows})==512
        for r in rows:
            r["reconstruction_seed"]=int(hashlib.sha256(r["request"].encode()).hexdigest()[:7],16)
            r["row_id"]=r["request"]
        raw[arm]=rows
    attempts=[]
    # Recover the first attempt's completed native evidence. A partial job or
    # failed cold initialization is not a scientific endpoint.
    first=P/"p96/B1/work/p96/work"
    reused={}
    for record in first.glob("*/delivery.json"):
        result=json.loads(record.read_text())
        assert result["key"]==record.parent.name
        src=Path(result["source_path"])
        original=json.loads(src.read_text())
        if original["status"]=="TIMEOUT":
            continue
        reused[result["key"]]=result
    print("first completed jobs reused",len(reused),flush=True)
    warm = H/"workers"
    pool=[ColdWarmup(warm/f"{i:02}") for i in range(WORKERS)]
    def reconstruct(worker,pairs):
        out={}
        for index,(key,r) in enumerate(pairs,1):
            work=H/"jobs"/key
            receipt=worker.call(r["slices"],r["reconstruction_seed"],0,work)
            file=receipt.get("cif")
            parsed=False
            geom_file=None
            if file:
                p=Path(file)
                assert sha(p)==receipt["cif_sha256"]
                structure=Structure.from_file(p)
                geom_file=p.with_suffix(".json")
                assert len(structure)>0 and geom_file.is_file()
                parsed=True
            details=receipt.get("diagnostics",{})
            result=dict(key=key,status=receipt["status"],reason=receipt.get("reason"),parsed=parsed,
                native_valid=receipt.get("native_pass"),valid=receipt["status"]=="UNIQUE_CIF" and parsed,
                relax_converged=details.get("relax_converged"),relax_ran=details.get("relax_ran"),
                cif=file,cif_sha256=receipt.get("cif_sha256"),structure_json=str(geom_file) if parsed else None,
                structure_sha256=sha(geom_file) if parsed else None,
                source_path=str(work / ("deadline.json" if receipt["status"]=="TIMEOUT" else "guarded_result.json")),
                cpu_receipt_s=receipt.get("wall_s",details.get("release_wall_s")))
            dump(work/"delivery.json",result)
            out[key]=result
            if index%8==0:
                print("finished lane",worker.base.name,index,len(pairs),flush=True)
        return out
    warm_start=monotonic()
    try:
        with ThreadPoolExecutor(max_workers=WORKERS) as runner:
            # Bound the simultaneous cold read bursts from the shared filesystem.
            for i in range(0,WORKERS,4):
                for ready in runner.map(lambda w:w.start(),pool[i:i+4]):
                    pass
            warm_s=monotonic()-warm_start
            print("PREWARM_READY",warm_s,flush=True)
            for arm,rows in raw.items():
                start=monotonic()
                preexisting=set(reused)
                pairs={job_key(r):r for r in rows if r["status"]=="ACCEPTED" and job_key(r) not in reused}
                ordered=sorted(pairs.items())
                options=[runner.submit(reconstruct,w,ordered[i::WORKERS]) for i,w in enumerate(pool)]
                for option in options:
                    reused.update(option.result())
                elapsed=monotonic()-start
                output=[]
                cost=0.0
                for r in rows:
                    if r["status"]=="ACCEPTED":
                        q=reused[job_key(r)]
                        sample=q.get("cpu_receipt_s")
                        if sample is None:
                            sample=json.loads(Path(q["source_path"]).read_text()).get("wall_s",0.)
                        cost+=float(sample or 0.)
                    else:
                        q=dict(status=r["status"],valid=False,parsed=False,cif=None)
                    output.append(dict(r,geometry=q))
                target=H/arm
                target.mkdir()
                dump(target/"endpoint_records.json",output)
                # Timings for cached jobs require a replay estimate to charge the same
                # work to each arm. Keep measured wall separate from replay.
                jobs={job_key(r) for r in rows if r["status"]=="ACCEPTED"}
                status=dict(input=len(rows),workers=WORKERS,seconds=elapsed,unique_jobs=len(jobs),
                     new_jobs=len(ordered),cache_hits=len(jobs & preexisting),worker_s_all=cost,
                     statuses=dict(Counter(x["geometry"]["status"] for x in output)))
                dump(target/"geometry_receipt.json",status)
                print(arm,status,flush=True)
    finally:
        for w in pool:
            w.stop()
    dump(H/"receipt.json",dict(prewarm_wall_s=warm_s,total_wall_s=monotonic()-warm_start,
        initialization_limit_s=420,job_limit_s=90,workers=WORKERS))
if __name__=="__main__":
    run()
