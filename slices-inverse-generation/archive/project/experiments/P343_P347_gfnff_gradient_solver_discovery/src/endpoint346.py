"""P346 same-worker full P96 checkpoint for the Euler metric derivative identity."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import faulthandler
import json
from pathlib import Path
from random import Random
from resource import RUSAGE_SELF,getrusage
from hashlib import sha256
import subprocess
import sys
from tempfile import mkdtemp
from time import monotonic,perf_counter,process_time
import traceback
import numpy as np
from slices import core
from guarded_cpu96 import GeometryDeadline
from geometry import GeometryObjective
from algebra import OrderedTree
from stencil_share import StencilPlan
from replay import fp,harray,hash_file,dump,rss
from common import R as ROOT
from probes346 import euler_eval

OUT=ROOT/"P346_twenty_direction_pilots"/"N01_endpoint"
ARMS=("B0","P6_path","P6_joint","D01","Euler","D01_Euler")

def worker(folder):
    from reconstruction_backend import ReconstructionBackend,CpuGeometry
    clock=perf_counter()
    faulthandler.dump_traceback_later(30,repeat=True)
    engine=ReconstructionBackend(folder)
    engine.geometry=CpuGeometry(folder,engine.config)
    d=engine.geometry.original.DECODER
    calc=d.relaxer.relax_calc
    native_optimizer=core.fmin_l_bfgs_b
    native_coords=d.get_coordinates
    native_force=calc.calculate
    faulthandler.cancel_dump_traceback_later()
    dump(folder/"startup.json",dict(startup_s=perf_counter()-clock,peak_kib=getrusage(RUSAGE_SELF).ru_maxrss))
    (folder/"ready").touch()
    for line in sys.stdin:
        j=json.loads(line)
        arm=j["arm"]
        out=Path(j["folder"])
        stages=[]
        counts=Counter()
        force_info={}
        def force(*a,**k):
            counts["force_calls"]+=1
            ans=native_force(*a,**k)
            force_info["last_nequip"]={k:harray(calc.results[k]) for k in ("energy","forces","stress") if k in calc.results}
            if "forces" in calc.results:
                force_info["last_force_norm"]=fp(np.linalg.norm(calc.results["forces"],axis=1).max(initial=0))
            return ans
        def fit(fun,x,**opts):
            args=opts["args"]
            begin=perf_counter()
            bounds=np.asarray(opts["bounds"])
            stat=dict(x0_sha=harray(x),target_sha=harray(args[2]),bounds_sha=harray(bounds))
            stencil=None
            p=None
            def dense(v,n,path,span):
                return model.s@v
            def ordered(v,n,path,span):
                if np.isfinite(v).all():return p.lift(v)
                return native_coords(v,n,path,span)
            def objective(pt,*other):
                if stencil:stencil.start(pt)
                return fun(pt,*other)
            try:
                if arm.startswith("P6"):
                    model=GeometryObjective(args)
                    if arm=="P6_path":d.get_coordinates=dense
                elif arm.startswith("D01"):
                    p=OrderedTree(args[7],args[8],args[9])
                    if arm in ("D01","D01_Euler"):d.get_coordinates=ordered
                if arm in ("sparse","D01_sparse","D01_partition"):
                    stencil=StencilPlan(d,args,plan=p,mode=("partition" if arm=="D01_partition" else "sparse"))
                    d.get_coordinates=stencil.coordinate
                    d.all_distances=stencil.distances
            except (KeyError,ValueError,IndexError) as err:
                stat["setup_fallback"]=str(err)
                stencil=None;d.get_coordinates=native_coords
                if "all_distances" in d.__dict__:del d.all_distances
            if arm in ("Euler","D01_Euler"):
                model=GeometryObjective(args)
            def euler(x):
                lo,hi=bounds.T
                y,g,count=euler_eval(lambda z:fun(z,*args),model,x,lo,hi)
                counts["euler_gradients"]+=1
                counts["euler_native_f"]+=count+1
                if not np.isfinite(g).all():raise FloatingPointError("Euler numerical guard")
                return y,g
            setup=perf_counter()-begin
            try:
                if arm=="P6_joint" and "setup_fallback" not in stat:
                    ans=native_optimizer(model.analytic,x,**(opts|{"args":(),"approx_grad":False}))
                elif arm in ("Euler","D01_Euler"):
                    try:
                        ans=native_optimizer(euler,x,**(opts|{"args":(),"approx_grad":False}))
                    except FloatingPointError:
                        counts["euler_guard_fallback"]+=1
                        ans=native_optimizer(fun,x,**opts)
                else:
                    ans=native_optimizer(objective if stencil else fun,x,**opts)
            finally:
                d.get_coordinates=native_coords
                if "all_distances" in d.__dict__:del d.all_distances
            X,f,info=ans
            f_native=fun(X,*args) if arm in ("P6_joint","Euler","D01_Euler") else f
            stat.update(f_end=fp(f_native),reported_f=fp(f),x_end_sha=harray(X),nfev=info["funcalls"],nit=info["nit"],
               task=str(info["task"]),warnflag=info["warnflag"],solver_s=perf_counter()-begin,setup_s=setup)
            if stencil:stat.update(stencil.n_calls)
            stages.append(stat)
            return ans
        t=perf_counter();pc=process_time()
        core.fmin_l_bfgs_b=fit
        calc.calculate=force
        try:
            r=engine.reconstruct(j["raw"],seed=j["seed"],index=j["index"],folder=out,certificate=None,required_eos=True)
        except Exception as err:
            r=dict(status="WORKER_EXCEPTION",error=repr(err),traceback=traceback.format_exc())
        finally:
            core.fmin_l_bfgs_b=native_optimizer
            calc.calculate=native_force
        wall,cpu=perf_counter()-t,process_time()-pc
        cf=r.get("cif") or (r.get("diagnostics") or {}).get("diagnostic_cif")
        dump(out/"receipt.json",dict(case=j["case_id"],arm=arm,status=r["status"],result=r,optimizer=stages,
             native_forces=force_info,cif=cf,cif_sha=hash_file(cf) if cf else None,wall_s=wall,cpu_s=cpu,
             rss_peak=getrusage(RUSAGE_SELF).ru_maxrss,round=j["round"],**counts))

class Worker(GeometryDeadline):
    def start(self):
        self.base.mkdir(parents=True,exist_ok=True)
        self.session=Path(mkdtemp(dir=self.base,prefix="worker_"))
        with (self.session/"worker.log").open("x") as f:
            self.process=subprocess.Popen([sys.executable,"-u",str(Path(__file__).resolve()),"worker",str(self.session)],
                stdin=subprocess.PIPE,stdout=f,stderr=subprocess.STDOUT,text=True,start_new_session=True,cwd=self.session)
        if not self.await_file(self.session/"ready",monotonic()+420):
            self.stop()
            raise RuntimeError(f"Worker startup failure {self.session}")
    def run_case(self,entry):
        choices=list(ARMS)
        Random(int(sha256(("346"+entry["case_id"]).encode()).hexdigest(),16)).shuffle(choices)
        for idx,k in enumerate(choices):
            if self.process is None:self.start()
            p=OUT/"cases"/entry["case_id"]/k
            p.mkdir(parents=True,exist_ok=False)
            done=p/"receipt.json"
            j=dict(entry,folder=str(p),arm=k,round=idx)
            t=monotonic()
            self.process.stdin.write(json.dumps(j)+"\n");self.process.stdin.flush()
            tag="TIMEOUT";note="90 s native guard"
            try:ok=self.await_file(done,t+90.)
            except RuntimeError as e:
                ok=False;tag="WORKER_DIED";note=str(e)
            if not ok:
                self.stop()
                dump(done,dict(case=entry["case_id"],arm=k,status=tag,reason=note,round=idx,wall_s=monotonic()-t))
            q=json.loads(done.read_text())
            print(entry["case_id"],k,q["status"],round(q["wall_s"],4),flush=True)

def launch():
    entries=json.loads((ROOT/"manifests/p346_endpoint_roster.json").read_text())
    def session(group):
        with Worker(OUT/"workers"/str(group)) as w:
            for r in entries[group::6]:w.run_case(r)
    with ThreadPoolExecutor(max_workers=6) as ex:
        list(ex.map(session,range(6)))
if __name__=="__main__":
    if len(sys.argv)>1:worker(Path(sys.argv[2]))
    else:launch()
