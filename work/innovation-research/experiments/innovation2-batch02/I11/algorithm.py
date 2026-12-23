"""Cross-stage import sharing under a single-thread, immutable snapshot boundary."""
import sys,json,itertools
from pathlib import Path
B=Path(__file__).resolve().parents[1];E=B.parent
def plan(path):
 # Work = sum of independent cold import latencies. Shared ancestor may serve
 # a leaf only after prime_geometry, so release is constrained by the fork.
 prior=json.loads(path.read_bytes())
 import csv,statistics
 rows=list(csv.DictReader((path.parent/'timing.csv').open()))
 a=prior['shared'];release=prior['first_native']+2
 startup=statistics.median(float(r['selector'])-float(r['first_native'])-2 for r in rows)
 # Use observed import *modules*, no dependence on held-out compositions.
 from collections import Counter
 intr=json.loads((B/'config/import-costs.json').read_bytes())
 saved=sum(x[1] for x in intr['overlap'])/1.e6
 fork=intr['fork_seconds']
 costs={}
 for reuse in [0,1]:
  setup=max(0.,startup-reuse*saved)+reuse*fork
  finish=max(release,a if reuse else 0)+setup
  costs[reuse]=max(finish,prior['last_B3'])+.1*setup
 return dict(shared=bool(min(costs,key=costs.get)),overlap_estimate=saved,score=costs)
def unit(dev):
 d=plan(E/'innovation2-batch01/raw/timing_summary.json')
 assert d['shared'] and d['score'][1]<d['score'][0]
 return d
def install(loop):
 # No modification to frozen decode math. Record actual candidate event boundary.
 run=loop.run
 def measure(*args):
  t,r=run(*args);t['publication_dependency']='last_native';return t,r
 loop.run=measure
def launch():
 sys.path.insert(0,str(E/'innovation2-wave7/src'))
 import shared_geometry as orig
 import os,inspect,subprocess,tempfile
 from prime_worker import request_log,prelude
 from staged_bootstrap import Bootstrap
 def attach(addresses,receipt,context):
  pid=os.fork()
  if pid==0:
   try:
    os.sched_setaffinity(0,{10})
    worker=E/'GPU_RECON_4090/source/select_d4.py'
    ref=B.parents[3]/'slices-inverse-generation'
    fixed=[str(ref/'.rebuild_local/local-candidate-pool.py'),str(ref/'local_runs/run-fetch-resumed/assets/SLICES-v4.0.2')]
    t=orig.perf_counter()
    with request_log(receipt.parent/'d4-prime.log'):
     sys.argv=[str(worker),*fixed,str(receipt.parent/'prelude4'),'--select','3']
     exec(prelude(worker,'metrics111.D',True),{'__file__':str(worker),'__name__':'__main__'})
    (receipt.parent/'shared-d4.json').write_text(json.dumps(dict(pid=os.getpid(),start=t,end=orig.perf_counter(),core=10)))
    result=orig.worker_service(addresses/'d4','10',worker,[],context,compile(worker.read_bytes(),str(worker),'exec'))
    os._exit(result)
   except BaseException:
    orig.traceback.print_exc();os._exit(1)
  return pid
 if sys.argv[1]=='broker':
  code=inspect.getsource(orig.broker)
  assert code.count('children={}')==1
  scope=dict(vars(orig),attach=attach)
  exec(code.replace('children={}',"children={'d4':attach(addresses,receipt,context)}"),scope)
  _,_,a,r,cores,w,*fixed=sys.argv
  return scope['broker'](Path(a),Path(r),cores.split(','),Path(w),fixed)
 class Shared(orig.SharedBootstrap):
  def start(self,cores,env):
   plan0=plan(E/'innovation2-batch01/raw/timing_summary.json')
   assert plan0['shared']
   Bootstrap.start(self,cores,env)
   self.addresses=tempfile.TemporaryDirectory(prefix='joint-stage-');self.shared={}
   self.context.mkdir(exist_ok=True,parents=True)
   (self.context/'dag-plan.json').write_text(json.dumps(plan0))
   cpuenv=dict(env,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',CUDA_VISIBLE_DEVICES='')
   home=self.context/'shared'
   with (self.context/'broker.log').open('ab') as log:
    self.broker=subprocess.Popen(['taskset','-c',str(cores[-1]),sys.executable,'-Bu',str(Path(__file__).resolve()),'broker',self.addresses.name,str(home/'ready.json'),','.join(map(str,cores)),*self.fixed],env=cpuenv,stdout=log,stderr=log,start_new_session=True)
  def select_lane(self,env):
   with self.guard:
    if self.selector is None:
     def fail():raise RuntimeError('No unmeasured fallback')
     self.selector=orig.SharedLane('10',self.broker,Path(self.addresses.name)/'d4',fail)
     self.selector.close=self.selector.stop;self.pulse('d4')
    return self.selector
  def close(self):
   for t in self.plans:t.cancel();t.join()
   if self.selector:self.selector.stop()
   super().close()
 return orig.pipeline(bootstrap_class=Shared)
if __name__=='__main__':raise SystemExit(launch())
