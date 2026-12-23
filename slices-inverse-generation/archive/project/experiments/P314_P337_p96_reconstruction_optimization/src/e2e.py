"""Same-worker P96 confirmation. Stage2 per-request substitution, all other stages native."""
import faulthandler
import json
import sys
import subprocess
import traceback
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from random import Random
from resource import getrusage,RUSAGE_SELF
from tempfile import mkdtemp
from time import monotonic,process_time
import numpy as np
from algebra import OrderedTree
from profile96 import dump,rss,ROOT
from guarded_cpu96 import GeometryDeadline

OUT=ROOT/"P337_final_report/confirmation"
def worker(lane):
    from reconstruction_backend import ReconstructionBackend,CpuGeometry
    faulthandler.dump_traceback_later(30,repeat=True)
    e=ReconstructionBackend(lane)
    e.geometry=CpuGeometry(lane,e.config)
    core=e.geometry.original.DECODER
    source=core.get_coordinates
    faulthandler.cancel_dump_traceback_later()
    (lane/"ready").touch()
    for ln in sys.stdin:
        j=json.loads(ln)
        arm=j["arm"]
        directory=Path(j["folder"])
        bound=None
        plan=None
        mat=None
        calls=0
        fallbacks=0
        setups=0
        reasons=[]
        def transform(a,n,path,span):
            nonlocal bound,plan,mat,calls,fallbacks,setups
            calls+=1
            if bound is None or bound[0] is not path or bound[1] is not span:
                bound=(path,span)
                setups+=1
                try:
                    plan=OrderedTree(n,path,span)
                    mat=plan.matrix(len(a)) if arm=="M" else None
                    if arm=="R" and not np.array_equal(plan.lift(a).view(np.uint64),source(a,n,path,span).view(np.uint64)):
                        raise ValueError("first-point bitwise mismatch")
                except (ValueError,KeyError,IndexError) as err:
                    plan=None
                    reasons.append(str(err))
            if plan is None or not np.isfinite(a).all():
                fallbacks+=1
                return source(a,n,path,span)
            return mat@a if arm=="M" else plan.lift(a)
        if arm!="N":core.get_coordinates=transform
        wall=monotonic()
        cpu=process_time()
        before=rss()
        try:
            result=e.reconstruct(j["raw"],seed=j["seed"],index=j["index"],folder=directory,certificate=None,required_eos=True)
        except Exception as err:
            result={"status":"WORKER_EXCEPTION","error":repr(err),"traceback":traceback.format_exc()}
        finally:
            core.get_coordinates=source
        elapsed=monotonic()-wall
        consumed=process_time()-cpu
        h=None
        if result.get("cif") and Path(result["cif"]).is_file():
            h=sha256(Path(result["cif"]).read_bytes()).hexdigest()
        dump(directory/"receipt.json",dict(case=j["case"],arm=arm,status=result["status"],result=result,cif_sha256=h,
             wall_s=elapsed,cpu_s=consumed,rss_before_kib=before,rss_after_kib=rss(),
             peak_worker_kib=getrusage(RUSAGE_SELF).ru_maxrss,coordinate_calls=calls,topology_setups=setups,
             fallbacks=fallbacks,reasons=reasons))

class Confirm(GeometryDeadline):
    def start(self):
        self.base.mkdir(parents=True,exist_ok=True)
        self.session=Path(mkdtemp(dir=self.base,prefix="confirm_"))
        with (self.session/"worker.log").open("x") as f:
            self.process=subprocess.Popen([sys.executable,"-u",str(Path(__file__).resolve()),"worker",str(self.session)],
                stdin=subprocess.PIPE,stdout=f,stderr=subprocess.STDOUT,text=True,start_new_session=True,cwd=self.session)
        if not self.await_file(self.session/"ready",monotonic()+420):
            self.stop()
            raise RuntimeError("Confirmation worker startup timeout")
    def request(self,r,k,seq):
        if self.process is None:self.start()
        dest=OUT/"cases"/r["case_id"]/k
        dest.mkdir(parents=True,exist_ok=False)
        receipt=dest/"receipt.json"
        job=dict(case=r["case_id"],arm=k,raw=r["raw"],seed=r["seed"],index=r["index"],folder=str(dest))
        t=monotonic()
        self.process.stdin.write(json.dumps(job)+"\n")
        self.process.stdin.flush()
        reason="90 second process guard"
        status="TIMEOUT"
        try:ok=self.await_file(receipt,t+90)
        except RuntimeError as err:
            ok=False
            reason=str(err)
            status="WORKER_DIED"
        if not ok:
            self.stop()
            dump(receipt,dict(case=r["case_id"],arm=k,status=status,reason=reason,wall_s=monotonic()-t,cif_sha256=None,
                              coordinate_calls=None,fallbacks=None,cpu_s=None))
        print(seq,r["case_id"],k,json.loads(receipt.read_text())["status"],flush=True)

def launch():
    jobs=json.loads((ROOT/"manifests/heldout_roster.json").read_text())
    tasks=[]
    for r in jobs:
        arms=list("NRM")
        Random(int(sha256(r["case_id"].encode()).hexdigest(),16)).shuffle(arms)
        tasks.append((r,arms))
    OUT.mkdir(exist_ok=True)
    dump(OUT/"run_order.json",[{"case_id":r["case_id"],"arms":a} for r,a in tasks])
    def run_lane(k):
        with Confirm(OUT/"workers"/str(k)) as instance:
            for i,(r,arms) in enumerate(tasks[k::6]):
                for j,a in enumerate(arms):instance.request(r,a,(k,i,j))
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(run_lane,range(6)))
if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="worker":worker(Path(sys.argv[2]))
    else:launch()
