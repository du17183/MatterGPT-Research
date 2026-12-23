"""Complete P96 workbench, with isolated per-request objective hooks and hard deadlines."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from random import Random
from resource import getrusage,RUSAGE_SELF
from tempfile import mkdtemp
from time import perf_counter,process_time,monotonic
import faulthandler
import json
import os
import subprocess
import sys
import traceback
import numpy as np
from slices import core
from scipy.optimize import _lbfgsb
from guarded_cpu96 import GeometryDeadline
from derivatives import GeometryDerivatives, exact_step_points
from geometry import GeometryObjective,TorchGeometry
from study import R,D,Context,jd,sh,digest,dump,bit

def hfloat(x):
    return float(x) if np.isfinite(x) else None

def worker(folder):
    from reconstruction_backend import ReconstructionBackend,CpuGeometry
    import torch
    from pymatgen.core import Structure
    torch.set_num_threads(1)
    started=monotonic()
    faulthandler.dump_traceback_later(30,repeat=True)
    e=ReconstructionBackend(folder);e.geometry=CpuGeometry(folder,e.config)
    dec=e.geometry.original.DECODER
    orig_get=dec.get_coordinates
    orig_fit=core.fmin_l_bfgs_b
    orig_setulb=_lbfgsb.setulb
    calc=dec.relaxer.relax_calc
    calc_orig=calc.calculate
    faulthandler.cancel_dump_traceback_later()
    dump(folder/"startup.json",dict(init_s=monotonic()-started,peak_kib=getrusage(RUSAGE_SELF).ru_maxrss))
    (folder/"ready").touch()
    for line in sys.stdin:
        job=json.loads(line);arm=job["arm"];d=Path(job["folder"])
        stage=[]
        forces={}
        calls=Counter()
        def obs_calc(*a,**k):
            st=perf_counter()
            try:
                z=calc_orig(*a,**k)
                calls["force_calls"]+=1
                h=calc.results
                forces["last_nequip"]={t:digest(h[t]) for t in ("energy","forces","stress") if t in h}
                if "forces" in h:forces["last_force_norm"]=hfloat(np.linalg.norm(h["forces"],axis=1).max(initial=0.))
                if "energy" in h:forces["last_calculator_energy_eV"]=hfloat(h["energy"])
                return z
            finally:calls["force_s"]+=perf_counter()-st
        def fit(fn,x,**opts):
            from objective_budget import run_fit
            z,v,info,audit=run_fit(fn,x,opts,dec,arm,orig_fit,job["case_id"],d,job.get("verbose",False), len(stage))
            stage.append(audit)
            if audit.get("failure"):raise FloatingPointError(audit["failure"])
            return z,v,info
        write_orig=Structure.to
        def write_structure(structure,*args,**kw):
            name=kw.get("filename")
            observed=bool(name and str(name).endswith(".cif") and Path(name).is_relative_to(d))
            start=perf_counter()
            try:
                return write_orig(structure,*args,**kw)
            finally:
                if observed:
                    calls["cif_write_s"]+=perf_counter()-start
        Structure.to=write_structure
        calc.calculate=obs_calc;core.fmin_l_bfgs_b=fit
        st=monotonic();cpu=process_time()
        try:
            value=e.reconstruct(job["raw"],seed=job["seed"],index=job["index"],folder=d,certificate=None,
                                required_eos=job.get("eligible",True))
        except Exception as ex:
            value=dict(status="WORKER_EXCEPTION",error=repr(ex),trace=traceback.format_exc())
        finally:calc.calculate=calc_orig;core.fmin_l_bfgs_b=orig_fit;Structure.to=write_orig
        wall=monotonic()-st;cpu=process_time()-cpu
        diag=value.get("diagnostics") or {}
        cf=value.get("cif") or diag.get("diagnostic_cif")
        dump(d/"receipt.json",dict(case=job["case_id"],arm=arm,status=value["status"],result=value,optimizer=stage,native_forces=forces,
             cif=cf,cif_sha=sh(Path(cf)) if cf else None,wall_s=wall,cpu_s=cpu,peak_kib=getrusage(RUSAGE_SELF).ru_maxrss,order=job["order"],**calls))

class Lane(GeometryDeadline):
    def start(self):
        self.base.mkdir(parents=True,exist_ok=True)
        self.session=Path(mkdtemp(prefix="worker_",dir=self.base))
        with (self.session/"worker.log").open("x") as f:
            self.process=subprocess.Popen([sys.executable,"-u",str(Path(__file__).resolve()),"worker",str(self.session)],
                  stdin=subprocess.PIPE,stdout=f,stderr=subprocess.STDOUT,text=True,start_new_session=True,cwd=self.session)
        if not self.await_file(self.session/"ready",monotonic()+420):
            self.stop();raise RuntimeError(f"cold worker guard {self.session}")
    def block(self,r,arms,batch):
        chosen=list(arms)
        Random(int(sha256(r["case_id"].encode()).hexdigest(),16)).shuffle(chosen)
        for i,a in enumerate(chosen):
            d=D/"replays"/r["case_id"]/a
            if d.exists():
                if (d/"receipt.json").is_file():continue
                raise RuntimeError(f"Started trial without receipt {d}")
            if self.process is None:self.start()
            d.mkdir(parents=True,exist_ok=False)
            rec=d/"receipt.json"
            start=monotonic()
            self.process.stdin.write(json.dumps(dict(r,arm=a,folder=str(d),order=i,batch_policy=batch))+"\n")
            self.process.stdin.flush()
            tag="TIMEOUT";err="90-second native hard deadline"
            try:complete=self.await_file(rec,start+90)
            except RuntimeError as e:
                complete=False;tag="WORKER_DIED";err=str(e)
            if not complete:
                self.stop()
                dump(rec,dict(case=r["case_id"],arm=a,status=tag,wall_s=monotonic()-start,error=err,order=i))
            print(r["case_id"],a,jd(rec)["status"],round(jd(rec)["wall_s"],4),flush=True)
def launch():
    j=jd(R/"manifests/p351_run_lock.json")
    batch=j["batch"]
    arms=j["arms"]
    workers=int(os.environ.get("P351_WORKERS",6))
    jobs=j["roster"]
    def work(i):
        with Lane(D/"workers"/str(i)) as lane:
            for r in jobs[i::workers]:lane.block(r,arms,batch)
    with ThreadPoolExecutor(max_workers=workers) as pool:list(pool.map(work,range(workers)))
if __name__=="__main__":
    if len(sys.argv)>1:worker(Path(sys.argv[2]))
    else:launch()
