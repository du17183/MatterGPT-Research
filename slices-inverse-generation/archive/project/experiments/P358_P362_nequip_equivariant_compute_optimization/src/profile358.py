"""Read-only P96 CPU timing with guarded workers and immutable stage-input capture."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from functools import wraps
from hashlib import sha256
from pathlib import Path
from resource import getrusage,RUSAGE_SELF
from tempfile import mkdtemp
from time import perf_counter_ns,process_time_ns,monotonic
import gzip,json,os,sys,subprocess,traceback,csv,faulthandler

ROOT=Path(__file__).resolve().parents[1]
A=ROOT/"P358_nequip_source_and_runtime_audit"

class Meter:
    def __init__(self):
        self.stats=defaultdict(lambda:[0,0,0,0,0])
        self.stack=[]
        self.tape={}
        self.objective_n=0
    def observe(self,name,fn,*a,**kw):
        begin=perf_counter_ns()
        cpu=process_time_ns()
        level=[0,0]
        self.stack.append(level)
        error=False
        try:
            return fn(*a,**kw)
        except BaseException:
            error=True
            raise
        finally:
            c=process_time_ns()-cpu
            w=perf_counter_ns()-begin
            self.stack.pop()
            if self.stack:
                self.stack[-1][0]+=w
                self.stack[-1][1]+=c
            z=self.stats[name]
            z[0]+=1;z[1]+=w;z[2]+=c;z[3]+=w-level[0];z[4]+=int(error)
    def wrap(self,owner,key,label):
        f=getattr(owner,key)
        @wraps(f)
        def wrapped(*a,**kw):
            return self.observe(label,f,*a,**kw)
        setattr(owner,key,wrapped)
    def save(self,out):
        trace=dict(self.tape)
        if "obj_probes" in trace:
            trace["obj_probes"]=trace["obj_probes"][:20]
        with gzip.open(out/"inputs.json.gz","wt") as f:json.dump(trace,f,default=enc,allow_nan=False)

def enc(obj):
    import numpy as np
    if isinstance(obj,np.ndarray):return obj.tolist()
    if isinstance(obj,np.generic):return obj.item()
    if isinstance(obj,set):return sorted(obj)
    raise TypeError(type(obj).__name__)

def dump(p,o):
    tmp=p.with_suffix(".pending")
    tmp.write_text(json.dumps(o,default=enc,ensure_ascii=False,allow_nan=False)+"\n")
    tmp.replace(p)

def compact_lattice(fun):
    def rec(self):
        return fun(self)
    return rec

def setup(folder, meter):
    import reconstruction_backend as mod
    import slices.core as core
    import slices.gfnff_helper as helper
    import slices.relax_backends as rb
    from slices.tobascco_net import Net
    from slices._vendor.gfnff import GFNFFTopology
    from pymatgen.core import Structure
    import numpy as np
    engine=mod.ReconstructionBackend(folder)
    engine.geometry=mod.CpuGeometry(folder,engine.config)
    decoder=engine.geometry.original.DECODER
    for obj,n,label in (
        (mod,"validated_edges","p96_parse_normalize"),(mod,"solve","p96_graph_construct_solve"),(mod,"describe","p96_observation_family"),
        (engine.parser,"check_SLICES","p96_native_validate"),(decoder,"from_SLICES","legacy_parse_normalize"),
        (decoder,"check_SLICES","legacy_native_validate"),(decoder,"to_structures","connected_to_structures"),
        (decoder,"get_inner_p_target","gfnff_target"),(decoder,"convert_graph","slices_to_multigraph"),
        (decoder,"get_coordinates","tree_coordinates"),(engine.geometry.original,"neighbor_list","terminal_neighbor_guard"),
        (helper,"parse_nbf_text","nbf_text_to_array"),
        (Net,"simple_cycle_basis","legacy_cycles"),(Net,"get_lattice_basis","legacy_integer_lattice"),
        (Net,"get_cocycle_basis","legacy_cocycles"),(Net,"get_metric_tensor","legacy_metric"),
        (rb,"_optimize","ase_optimizer"),(rb,"preoptimize","overlap_guard"),
        (decoder.relaxer.relax_calc,"calculate","nequip_calculator"),
        (decoder,"relax","nequip_relax"),(decoder,"relax_large_cell1","nequip_relax_large"),(decoder,"relax_large_cell2","nequip_relax_large2"),
        (Structure,"to","cif_serialize"),(Structure,"from_file","cif_parse")):
        meter.wrap(obj,n,label)
    call=GFNFFTopology.from_nbf
    def topology(cls,*a,**kw):return meter.observe("gfnff_native_from_nbf",call,*a,**kw)
    GFNFFTopology.from_nbf=classmethod(topology)
    meter.wrap(GFNFFTopology,"to_legacy_lists","gfnff_list_export")
    original=decoder.get_nbf_blist
    def nbf():
        ans=meter.observe("nbf_build",original)
        meter.tape.update(atom_types=decoder.atom_types.copy(),edges=decoder.edge_indices.copy(),
            images=decoder.to_jimages.copy(),nbf=ans[0],center_bonds=ans[1])
        return ans
    decoder.get_nbf_blist=nbf
    g=core.run_gfnff_helper
    def get(*a,**kw):
        d=meter.observe("gfnff_helper",g,*a,**kw)
        meter.tape["gfnff"]=d
        return d
    core.run_gfnff_helper=get
    objective=decoder.func
    def func(x,*args):
        z=meter.observe("objective",objective,x,*args)
        meter.objective_n+=1
        if meter.objective_n in (1,2,3,6,12,24,48,96,192,384,768,1536,3072,6144,12288):
            if np.isfinite(z):
                meter.tape.setdefault("obj_probes",[]).append(dict(x=x.copy(),y=z,step=meter.objective_n))
        return z
    decoder.func=func
    opt=core.fmin_l_bfgs_b
    def fmin(fun,x,**kwargs):
        meter.tape["objective_args"]=kwargs["args"]
        meter.tape["x0"]=x.copy()
        meter.tape["bounds"]=kwargs["bounds"]
        val=meter.observe("lbfgsb",opt,fun,x,**kwargs)
        meter.tape["optimizer_result"]={"x":val[0],"fun":val[1],"nit":val[2]["nit"],"funcalls":val[2]["funcalls"],
                                       "warnflag":val[2]["warnflag"]}
        return val
    core.fmin_l_bfgs_b=fmin
    return engine,meter

def rss():
    return int(Path("/proc/self/statm").read_text().split()[1])*os.sysconf("SC_PAGE_SIZE")//1024

def worker(folder):
    from reconstruction_backend import ReconstructionBackend
    t=monotonic()
    faulthandler.dump_traceback_later(30, repeat=True)
    print("Starting CPU setup",folder,flush=True)
    from observe355 import before_setup, after_setup
    m=Meter()
    env=before_setup(m)
    e,m=setup(folder,m)
    env.update(after_setup(e,m))
    faulthandler.cancel_dump_traceback_later()
    dump(folder/"worker_ready.json",dict(init_s=monotonic()-t,peak_kib=getrusage(RUSAGE_SELF).ru_maxrss,stages=dict(m.stats),identity=env))
    (folder/"ready").touch()
    for line in sys.stdin:
        job=json.loads(line);out=Path(job["folder"])
        m.stats.clear();m.tape={};m.stack.clear();m.objective_n=0
        r0=rss()
        try:
            r=m.observe("p96_total",e.reconstruct,job["raw"],seed=job["seed"],index=job["index"],
                        folder=out,certificate=None,required_eos=True)
        except Exception as exc:
            r=dict(status="WORKER_EXCEPTION",reason=repr(exc),traceback=traceback.format_exc(),cif=None)
        result=dict(request=job["label"],result=r,stages=dict(m.stats),rss_before_kib=r0,rss_after_kib=rss(),
                    rss_peak_process_kib=getrusage(RUSAGE_SELF).ru_maxrss)
        dump(out/"timing_receipt.json",result)
        if m.tape:
            try:m.save(out)
            except (TypeError,ValueError) as exc:(out/"capture_error.txt").write_text(repr(exc)+"\n")
        dump(out/"guarded_result.json",r)

def launch(base,which,parallel=8):
    from guarded_cpu96 import GeometryDeadline
    class ProfileWorker(GeometryDeadline):
        def start(self):
            self.base.mkdir(parents=True,exist_ok=True)
            self.session=Path(mkdtemp(dir=self.base,prefix="lane_"))
            f=self.session/"worker.log"
            with f.open("x") as log:
                self.process=subprocess.Popen([sys.executable,"-u",str(Path(__file__).resolve()),"worker",str(self.session)],
                    stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,text=True,start_new_session=True,cwd=self.session)
            if not self.await_file(self.session/"ready",monotonic()+420):
                self.stop()
                raise RuntimeError(f"Worker startup timeout {f}")
        def profile(self,r):
            if self.process is None:self.start()
            out=base/"cases"/r["case_id"]
            out.mkdir(parents=True,exist_ok=False)
            receipt=out/"guarded_result.json"
            t=monotonic()
            job=dict(label=r["case_id"],raw=r["raw"],seed=r["seed"],index=r["index"],folder=str(out))
            self.process.stdin.write(json.dumps(job)+"\n");self.process.stdin.flush()
            try:
                ok=self.await_file(receipt,t+90)
            except RuntimeError as exc:
                self.stop()
                ok=False
                forced="WORKER_DIED"
                note=str(exc)
            else:
                forced="TIMEOUT"
                note="90 s hard wall-clock watchdog"
            if not ok:
                self.stop()
                dump(out/"deadline.json",dict(status=forced,reason=note,wall_s=monotonic()-t))
            else:
                data=json.loads(receipt.read_text())
                print(r["case_id"],data["status"],round(data.get("wall_s",0),3),flush=True)
    tasks=json.loads((ROOT/"manifests"/which).read_text())
    def work(lane):
        with ProfileWorker(base/"workers"/str(lane)) as p:
            for t in tasks[lane::parallel]:
                p.profile(t)
    with ThreadPoolExecutor(max_workers=parallel) as ex:
        list(ex.map(work,range(parallel)))
if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="worker":
        worker(Path(sys.argv[2]))
    else:
        launch(A/"profile", "reconstruction60.json",parallel=int(os.environ.get("P358_LANES","8")))
