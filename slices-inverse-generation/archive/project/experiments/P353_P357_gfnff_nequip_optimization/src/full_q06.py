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
from derivatives import GeometryDerivatives
from geometry import GeometryObjective,TorchGeometry
from study import Context,jd,sh,digest,dump,bit
from common353 import ROOT as R,D as PILOT_DIR
D=PILOT_DIR/"q06_full_p96"

def hfloat(x):
    return float(x) if np.isfinite(x) else None

def worker(folder):
    from reconstruction_backend import ReconstructionBackend,CpuGeometry
    import torch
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
    import ctypes
    from common353 import PROJECT
    library=next((PROJECT/"repositories/SLICES-v4.0.2/src/slices/_vendor/gfnff.libs").glob("libgomp-*"))
    gomp=ctypes.CDLL(str(library))
    gomp.omp_set_num_threads.argtypes=[ctypes.c_int]
    gomp.omp_get_max_threads.restype=ctypes.c_int
    original_gfn=core.run_gfnff_helper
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
            ts=perf_counter()
            args=opts["args"]
            ctxt=Context(args,opts)
            lo,hi=np.asarray(opts["bounds"]).T
            scheme={}
            profile=Counter()
            grad_time=0.
            stage_scalar_f=0
            option=arm not in ("B0","B1","B2")
            q=GeometryDerivatives(ctxt) if option else None
            def base(p,*xx):
                nonlocal stage_scalar_f
                stage_scalar_f+=1
                return fn(p,*xx)
            if arm=="B1":dec.get_coordinates=lambda arcs,*u:ctxt.tree.lift(arcs)
            if arm=="B2":
                ps=GeometryObjective(args).s
                dec.get_coordinates=lambda arcs,*u:ps@arcs
            if arm=="B5":
                ad=TorchGeometry(q.p6_prepare(),torch)
            if arm=="B9":
                p6=q.p6_prepare()
            def fg(p):
                nonlocal grad_time
                t=perf_counter()
                if arm=="B4":
                    y=q.native(p);g=q.analytic(p)
                elif arm=="B5":
                    y=q.native(p);_,g=ad.evaluate(p,mixed=False)
                elif arm in ("B6","B6_GF2"):
                    y,g=q.vector_forward(p,lo,hi,policy=job["batch_policy"])
                elif arm=="B7":
                    y=q.native(p);g=q.hybrid(p,lo,hi)
                elif arm=="B9":
                    y=q.native(p);_,g=p6.analytic(p)
                else:raise RuntimeError(f"unknown arm {arm}")
                grad_time+=perf_counter()-t
                if np.shape(g)!=p.shape or not np.isfinite(g).all() or not np.isfinite(y):
                    raise FloatingPointError(" nonfinite or shape invalid")
                return y,g
            def count(*a,**k):
                value=orig_setulb(*a,**k)
                profile[tuple(map(int,a[11]))]+=1
                return value
            start=perf_counter()
            try:
                _lbfgsb.setulb=count
                if option:
                    z,v,info=orig_fit(fg,x,**(opts|{"approx_grad":False,"args":()}))
                else:z,v,info=orig_fit(base,x,**opts)
            finally:
                _lbfgsb.setulb=orig_setulb
                dec.get_coordinates=orig_get
            duration=perf_counter()-ts
            scheme.update(x0_sha=digest(x),f_end=hfloat(core.SLICES.func(dec,z,*args)),reported_f=hfloat(v),x_end_sha=digest(z),
                target_sha=digest(args[2]),bounds_sha=digest(opts["bounds"]),nit=info["nit"],task=info["task"],warnflag=info["warnflag"],
                nfev=info["funcalls"],n_gradient=sum(n for key,n in profile.items() if key[0]==3),line_trials=profile[3,302],
                native_trial_f=0,stage2_wall_s=duration,prepare_s=start-ts,joint_fg_wall_s=grad_time,
                projected_gradient=hfloat(np.linalg.norm(z-np.clip(z-info["grad"],lo,hi),np.inf)))
            if q:
                scheme.update(q.tr)
                scheme["native_trial_f"]=q.tr["batch_trial_points"]
                scheme["materialized_f_values"]=q.tr["native_scalar_F"]+q.tr["batch_trial_points"]
            else:
                scheme["native_scalar_F"]=stage_scalar_f
                scheme["materialized_f_values"]=stage_scalar_f
                scheme["native_trial_f"]=stage_scalar_f-scheme["n_gradient"]
            stage.append(scheme)
            return z,v,info
        def in_gfn(*args,**kwargs):
            threads=2 if arm=="B6_GF2" else 1
            before=gomp.omp_get_max_threads()
            if before!=1:raise RuntimeError(f"unexpected vendor thread state {before}")
            gomp.omp_set_num_threads(threads)
            assert gomp.omp_get_max_threads()==threads
            start=perf_counter();cpu_start=process_time()
            try:return original_gfn(*args,**kwargs)
            finally:
                calls["gfn_wall_s"]+=perf_counter()-start
                calls["gfn_cpu_s"]+=process_time()-cpu_start
                calls["vendor_threads"]=threads
                gomp.omp_set_num_threads(before)
        calc.calculate=obs_calc;core.fmin_l_bfgs_b=fit
        core.run_gfnff_helper=in_gfn
        st=monotonic();cpu=process_time()
        try:
            value=e.reconstruct(job["raw"],seed=job["seed"],index=job["index"],folder=d,certificate=None,required_eos=True)
        except Exception as ex:
            value=dict(status="WORKER_EXCEPTION",error=repr(ex),trace=traceback.format_exc())
        finally:calc.calculate=calc_orig;core.fmin_l_bfgs_b=orig_fit;core.run_gfnff_helper=original_gfn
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
    j=jd(R/"manifests/p356_q06_full_roster.json")
    batch=j["batch"]
    arms=j["arms"]
    workers=int(os.environ.get("P356_WORKERS",6))
    jobs=j["roster"]
    def work(i):
        with Lane(D/"workers"/str(i)) as lane:
            for r in jobs[i::workers]:lane.block(r,arms,batch)
    with ThreadPoolExecutor(max_workers=workers) as pool:list(pool.map(work,range(workers)))
if __name__=="__main__":
    if len(sys.argv)>1:worker(Path(sys.argv[2]))
    else:launch()
