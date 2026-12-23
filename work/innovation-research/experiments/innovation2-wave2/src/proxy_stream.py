"""Release frozen proxy jobs at endpoint readiness and join by original candidate order."""
from concurrent.futures import Future
import json
import os
from pathlib import Path
from queue import Queue
import select
import signal
import subprocess
from threading import Lock, Thread
from time import perf_counter


def invoke(p,data,timeout):
    p.stdin.write(json.dumps(data,allow_nan=False)+"\n")
    p.stdin.flush()
    if not select.select([p.stdout],[],[],timeout)[0]:
        raise TimeoutError("Frozen proxy reply missed the hard operation deadline")
    line=p.stdout.readline()
    if not line:
        raise RuntimeError("Frozen proxy worker exited before publishing its reply")
    record=json.loads(line)
    if "error" in record:
        raise RuntimeError(record["error"])
    if record["id"]!=data["id"] or record["data"]["structure_sha256"]!=data["geometry"]["structure_sha256"]:
        raise RuntimeError("Frozen proxy returned a different structure identity")
    return record["data"]


class ProxyLane:
    def __init__(self,kind,ref,work):
        self.kind=kind
        self.root=work/(kind+"-resident")
        self.script=ref/".rebuild_local/local-candidate-pool.py"
        self.python=ref/(".venv-rebuild" if kind=="p0" else ".venv-alignn")/"bin/python"
        self.resource={key:str(value) for key,value in dict(
            upstream=ref/"local_runs/run-fetch-resumed/assets/SLICES-v4.0.2",
            model_l=next(ref.glob("recovery_assets/restored/experiments/P407_*/runtime/nequip/NequIP-OAM-L-*.pth")),
            evaluators=next(ref.glob("recovery_assets/extracted/supplement/d4-alignn-*/experiments/P76_*/evaluators"))).items()}
        self.jobs=Queue(maxsize=256)
        self.lock=Lock()
        self.locations={}
        self.epoch=0
        self.thread=Thread(target=self.serve,name=f"{kind}-dispatcher")
        self.thread.start()

    @staticmethod
    def stop(p):
        if p is not None:
            p.stdin.close()
            try:
                p.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid,signal.SIGKILL)
                p.wait(timeout=3)
            p.stdout.close()

    def launch(self):
        self.epoch+=1
        home=self.root/f"worker-{self.epoch}"
        home.mkdir(parents=True)
        script=Path(__file__).with_name("resident_proxy.py")
        env=dict(os.environ,CUDA_VISIBLE_DEVICES="",OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1")
        p=subprocess.Popen([str(self.python),"-Bu",str(script),self.kind,str(self.script),
            str(home),str(home/"worker.log")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,env=env,text=True,
            start_new_session=True)
        p.stdin.write(json.dumps(self.resource)+"\n")
        p.stdin.flush()
        return p

    def serve(self):
        p=None
        try:
            while (item:=self.jobs.get()) is not None:
                folder,row,reply=item
                started=perf_counter()
                try:
                    if p is None:
                        p=self.launch()
                    value=invoke(p,dict(id=f'{folder.name}:{row["row_id"]}',geometry=row["geometry"]),120)
                    reply.set_result((value,started,perf_counter()))
                except (ValueError,RuntimeError,OSError) as ex:
                    self.stop(p)
                    p=None
                    reply.set_exception(ex)
        finally:
            self.stop(p)

    def submit(self,folder,row):
        key=(folder.resolve(),row["row_id"])
        with self.lock:
            previous=self.locations.get(key)
            if previous is not None:
                digest,waiter=previous
                if digest!=row["geometry"]["structure_sha256"]:
                    raise ValueError("One logical candidate has two distinct structure hashes")
                return waiter
            waiter=Future()
            self.locations[key]=(row["geometry"]["structure_sha256"],waiter)
        self.jobs.put((folder,row,waiter))
        return waiter

    def finish(self,folder,log,timeout):
        start=perf_counter()
        folder=folder.resolve()
        work=folder/"evaluation/work"
        dest=work/self.kind
        rows=json.loads((work/"endpoint_records.json").read_bytes())
        valid=[r for r in rows if r["geometry"]["valid"]]
        futures=[self.submit(folder,row) for row in valid]
        try:
            ready=[f.result(timeout=max(0.001,start+timeout-perf_counter())) for f in futures]
            dest.mkdir()
            results=dest/"predictions.jsonl"
            with results.open("x") as f:
                for value,_,_ in ready:
                    f.write(json.dumps(value,allow_nan=False)+"\n")
            log.write_text(json.dumps(dict(published=len(ready),resident=True),indent=2)+"\n")
            with self.lock:
                for row in valid:
                    del self.locations[folder,row["row_id"]]
            return dict(start=start,end=perf_counter(),returncode=0,log=str(log),
                        first_proxy_started=min(s for _,s,_ in ready),last_proxy_finished=max(t for _,_,t in ready),
                        published=len(ready))
        except (ValueError,RuntimeError,OSError,TimeoutError) as ex:
            log.write_text(f"{type(ex).__name__}: {ex}\n")
            return dict(start=start,end=perf_counter(),returncode=1,log=str(log))

    def close(self):
        self.jobs.put(None)
        self.thread.join()


class Stream:
    def __init__(self,ref,out,eager):
        self.ref,self.out,self.eager=ref,out,eager
        self.lanes={}
        self.lock=Lock()

    def lane(self,kind):
        with self.lock:
            if kind not in self.lanes:
                self.lanes[kind]=ProxyLane(kind,self.ref,self.out)
            return self.lanes[kind]

    def publish(self,folder,row):
        if self.eager and row["geometry"]["valid"]:
            for kind in ("p0","alignn"):
                self.lane(kind).submit(folder,row)

    def close(self):
        for lane in self.lanes.values():
            lane.close()
