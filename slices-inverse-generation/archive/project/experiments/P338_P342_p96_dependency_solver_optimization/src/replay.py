"""Instrument independent P96 workers, keeping wrapper state request-local."""
import copy
import faulthandler
import gzip
import json
import os
import subprocess
import sys
import traceback
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from random import Random
from resource import RUSAGE_SELF,getrusage
from tempfile import mkdtemp
from time import monotonic,perf_counter,process_time

import numpy as np
from algebra import OrderedTree
from geometry import GeometryObjective
from guarded_cpu96 import GeometryDeadline
from profile96 import dump,rss,enc
from slices import core

ROOT=Path(__file__).resolve().parents[1]
STAGE=ROOT/"P338_d01_p6_fair_comparison"
ALL=["B0","B1","B2","B3","B4"]

def fp(x):return float(x) if np.isfinite(x) else None
def harray(x):
    a=np.asarray(x)
    return sha256(f"{a.shape}|{a.dtype}|".encode()+a.tobytes()).hexdigest()
def hash_file(path):
    return sha256(Path(path).read_bytes()).hexdigest()

class SingleFlight:
    """Per-lane P338 repetition control. Structured return must be copied before reuse."""
    def __init__(self):
        self.key=None
        self.value=None
    def obtain(self,fn,nbf,identity,stats):
        t=perf_counter()
        k=(identity,nbf)
        found=self.key==k
        stats["gfn_lookup_s"]+=perf_counter()-t
        stats["gfn_calls"]+=1
        if found:
            stats["gfn_hits"]+=1
            start=perf_counter()
            result=copy.deepcopy(self.value)
            stats["gfn_copy_s"]+=perf_counter()-start
            return result
        start=perf_counter()
        ans=fn(nbf)
        stats["gfn_native_s"]+=perf_counter()-start
        start=perf_counter()
        self.key=k
        self.value=copy.deepcopy(ans)
        stats["gfn_copy_s"]+=perf_counter()-start
        return ans
    def clear(self):
        self.key=self.value=None

def worker(folder):
    from reconstruction_backend import ReconstructionBackend,CpuGeometry,Config
    from scipy.optimize._lbfgsb_py import _lbfgsb
    from slices.gfnff_helper import _selected_params
    faulthandler.dump_traceback_later(30,repeat=True)
    begin=monotonic()
    engine=ReconstructionBackend(folder)
    engine.geometry=CpuGeometry(folder,engine.config)
    decoder=engine.geometry.original.DECODER
    native_coord=decoder.get_coordinates
    native_solver=core.fmin_l_bfgs_b
    native_gfn=core.run_gfnff_helper
    _name,param=_selected_params()
    cfg=ROOT/"manifests/runtime_lock.sha256"
    identity=(hash_file(cfg) if cfg.exists() else None,str(Config()),str(_name),hash_file(param),sys.version)
    banks={"B3":SingleFlight(),"B4":SingleFlight()}
    calc=decoder.relaxer.relax_calc
    native_calc=calc.calculate
    native_setulb=_lbfgsb.setulb
    faulthandler.cancel_dump_traceback_later()
    dump(folder/"startup.json",dict(init_s=monotonic()-begin,peak_kib=getrusage(RUSAGE_SELF).ru_maxrss))
    (folder/"ready").touch()
    for ln in sys.stdin:
        j=json.loads(ln)
        out=Path(j["folder"])
        arm=j["arm"]
        stats=Counter()
        solver=[]
        cache=banks.get(arm)
        if cache and j["cache_regime"]=="cold":cache.clear()
        stage18={}
        active={}
        profile_block={}
        retain=j.get("capture",False)
        audit={}
        def observed_gfn(nbf):
            if cache:return cache.obtain(native_gfn,nbf,identity,stats)
            start=perf_counter()
            stats["gfn_calls"]+=1
            try:return native_gfn(nbf)
            finally:stats["gfn_native_s"]+=perf_counter()-start
        def observed_calc(*a,**k):
            start=perf_counter()
            stats["force_calls"]+=1
            try:
                ans=native_calc(*a,**k)
                output=calc.results
                audit["last_nequip"]={key:harray(output[key]) for key in ("energy","forces","stress") if key in output}
                if "forces" in output:
                    audit["last_force_norm"]=fp(np.linalg.norm(output["forces"],axis=1).max(initial=0))
                return ans
            finally:stats["force_total_s"]+=perf_counter()-start
        def observed_coordinate(arcs,n,path,span):
            if not active or active.get("span") is not span or active.get("path") is not path:
                return native_coord(arcs,n,path,span)
            if arm=="B1":
                mat=active.get("matrix")
                return mat@arcs if mat is not None else native_coord(arcs,n,path,span)
            plan=active.get("ordered")
            if plan is None or not np.isfinite(arcs).all():
                stats["coord_fallbacks"]+=1
                return native_coord(arcs,n,path,span)
            if not active.get("checked"):
                candidate=plan.lift(arcs)
                base=native_coord(arcs,n,path,span)
                active["checked"]=True
                if not np.array_equal(candidate.view(np.uint64),base.view(np.uint64)):
                    active["ordered"]=None
                    stats["coord_fallbacks"]+=1
                    return base
                return candidate
            return plan.lift(arcs)
        def fit(fn,x,**kwargs):
            start=perf_counter()
            x=np.array(x,copy=True)
            args=kwargs["args"]
            bounds=np.asarray(kwargs["bounds"],dtype=float)
            current=dict(x0_sha=harray(x),target_sha=harray(args[2]),bounds_sha=harray(bounds),initial_objective=None)
            old_cb=kwargs.get("callback")
            trace=Counter()
            transition=[]
            function_count=0
            best_cache={}
            def rc(*a,**k):
                ret=native_setulb(*a,**k)
                if isinstance(a[11],np.ndarray) and a[11].dtype.kind in "iu":
                    task=tuple(map(int,a[11]))
                else:
                    legacy=a[11]
                    task=str(legacy.tobytes().split(b"\0")[0],errors="replace") if hasattr(legacy,"tobytes") else str(legacy)
                label=str(task)
                trace[label]+=1
                if retain:transition.append(dict(task=label,f=fp(a[5]),x=harray(a[1]),grad_inf=fp(np.max(np.abs(a[6])))))
                return ret
            def fun(point,*args2):
                nonlocal function_count
                function_count+=1
                if cache:
                    t=perf_counter()
                    key=point.tobytes()
                    hit=key in best_cache
                    stats["objective_lookup_s"]+=perf_counter()-t
                    if hit:
                        stats["objective_hits"]+=1
                        return best_cache[key]
                y=fn(point,*args2)
                stats["objective_exec"]+=1
                if function_count==1:current["initial_objective"]=fp(y)
                if cache:best_cache[key]=y
                return y
            def callback(vec):
                if retain:profile_block.setdefault("iterates",[]).append(np.array(vec).tolist())
                if old_cb:old_cb(vec)
            if arm in ("B1","B2","B4"):
                t=perf_counter()
                try:
                    active.update(path=args[8],span=args[9])
                    if arm=="B1":active["matrix"]=GeometryObjective(args).s
                    else:active["ordered"]=OrderedTree(args[7],args[8],args[9])
                except (KeyError,IndexError,ValueError) as err:
                    current["stage_setup_fallback"]=str(err)
                stats["stage_setup_s"]+=perf_counter()-t
            opts=dict(kwargs,callback=callback)
            if retain:_lbfgsb.setulb=rc
            try:
                ans=native_solver(fun,x,**opts)
            finally:
                _lbfgsb.setulb=native_setulb
                active.clear()
            point,val,info=ans
            lo,hi=bounds.T
            grad=info["grad"]
            pg=point-np.clip(point-grad,lo,hi)
            current.update(f_end=fp(val),x_end_sha=harray(point),grad_inf=fp(np.max(np.abs(grad))),
                projected_grad_inf=fp(np.max(np.abs(pg))),bound_hits=int(np.sum((point==lo)|(point==hi))),nit=info["nit"],
                nfev=info["funcalls"],task=str(info["task"]),warnflag=info["warnflag"],
                solver_s=perf_counter()-start,objective_cache_entries=len(best_cache))
            if retain:
                profile_block.update(x0=x,args=args,opts={k:v for k,v in kwargs.items() if k not in ("args","callback")},
                    output={"x":point,"f":fp(val),"info":info},reverse_communication=transition,task_counts=dict(trace))
            solver.append(current)
            return ans
        core.run_gfnff_helper=observed_gfn
        core.fmin_l_bfgs_b=fit
        calc.calculate=observed_calc
        if arm in ("B1","B2","B4"):decoder.get_coordinates=observed_coordinate
        t=perf_counter()
        c=process_time()
        before=rss()
        try:
            result=engine.reconstruct(j["raw"],seed=j["seed"],index=j["index"],folder=out,certificate=None,required_eos=True)
        except Exception as err:
            result=dict(status="WORKER_EXCEPTION",error=repr(err),traceback=traceback.format_exc())
        elapsed,cpu=perf_counter()-t,process_time()-c
        core.run_gfnff_helper=native_gfn
        core.fmin_l_bfgs_b=native_solver
        calc.calculate=native_calc
        decoder.get_coordinates=native_coord
        if retain and profile_block:
            with gzip.open(out/"solver_trace.json.gz","wt") as f:json.dump(profile_block,f,default=enc)
        diag=result.get("diagnostics") or {}
        cif=result.get("cif") or diag.get("diagnostic_cif")
        dump(out/"receipt.json",dict(case=j["case_id"],arm=arm,regime=j["cache_regime"],status=result["status"],round=j["round"],
             result=result,optimizer=solver,native_forces=audit,cif_sha=hash_file(cif) if cif else None,cif=cif,wall_s=elapsed,cpu_s=cpu,
             rss_before=before,rss_after=rss(),rss_peak=getrusage(RUSAGE_SELF).ru_maxrss,cache_physical_bytes=sys.getsizeof(cache.value) if cache else 0,
             **dict(stats)))

class Lane(GeometryDeadline):
    def start(self):
        self.base.mkdir(parents=True,exist_ok=True)
        self.session=Path(mkdtemp(dir=self.base,prefix="lane_"))
        with (self.session/"worker.log").open("x") as f:
            self.process=subprocess.Popen([sys.executable,"-u",str(Path(__file__).resolve()),"worker",str(self.session)],
                stdin=subprocess.PIPE,stdout=f,stderr=subprocess.STDOUT,text=True,start_new_session=True,cwd=self.session)
        if not self.await_file(self.session/"ready",monotonic()+420):
            self.stop()
            raise RuntimeError(f"Separate startup watchdog {self.session}")
    def request(self,r,arm,regime,order):
        if self.process is None:self.start()
        d=STAGE/"replays"/r["case_id"]/regime/arm
        d.mkdir(parents=True,exist_ok=False)
        rec=d/"receipt.json"
        j=dict(r,folder=str(d),arm=arm,cache_regime=regime,round=order,capture=(arm=="B0" and regime=="cold"))
        t=monotonic()
        self.process.stdin.write(json.dumps(j)+"\n")
        self.process.stdin.flush()
        tag="TIMEOUT";reason="90 second P96 guard"
        try:ok=self.await_file(rec,t+90.)
        except RuntimeError as err:
            ok=False;tag="WORKER_DIED";reason=str(err)
        if not ok:
            self.stop()
            dump(rec,dict(case=r["case_id"],arm=arm,regime=regime,round=order,status=tag,reason=reason,wall_s=monotonic()-t))
        obj=json.loads(rec.read_text())
        print(r["case_id"],regime,arm,obj["status"],round(obj["wall_s"],4),flush=True)

def main():
    tasks=json.loads((ROOT/"manifests/development.json").read_text())
    lanes=int(os.environ.get("P338_LANES",8))
    def work(rank):
        with Lane(STAGE/"workers"/str(rank)) as lane:
            for r in tasks[rank::lanes]:
                modes=ALL.copy()
                Random(int(sha256(("338-ord"+r["case_id"]).encode()).hexdigest(),16)).shuffle(modes)
                for process,arms in [("cold",modes),("warm",modes[::-1])]:
                    if process=="warm" and not r["warm"]:continue
                    for k,arm in enumerate(arms):lane.request(r,arm,process,k)
    with ThreadPoolExecutor(max_workers=lanes) as ex:
        list(ex.map(work,range(lanes)))

if __name__=="__main__":
    if len(sys.argv)>1:worker(Path(sys.argv[2]))
    else:main()
