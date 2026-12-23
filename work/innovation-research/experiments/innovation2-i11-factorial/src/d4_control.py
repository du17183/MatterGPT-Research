"""CPU-only post-study microcontrol. Identical D4 prelude, cold interpreter vs inherited CPU broker. No D4 ranking requests."""
import os,sys,subprocess,tempfile,json,hashlib,time
from pathlib import Path
B=Path(__file__).resolve().parents[1];E=B.parent;REF=B.parents[3]/'slices-inverse-generation'
sys.path.insert(0,str(E/'innovation2-wave7/src'))
from prime_worker import GeometryContext,prime_geometry,prelude,request_log
from pipeline_adapter import Adapter
worker=E/'GPU_RECON_4090/source/select_d4.py'
def snapshot(home):
 os.sched_setaffinity(0,{10})
 mod=set(sys.modules)
 t=time.perf_counter()
 with request_log(home/'d4.log'):
  sys.argv=[str(worker),str(REF/'.rebuild_local/local-candidate-pool.py'),str(REF/'local_runs/run-fetch-resumed/assets/SLICES-v4.0.2'),str(home/'prelude4'),'--select','3']
  exec(prelude(worker,'metrics111.D',True),{'__file__':str(worker),'__name__':'__main__'})
 now=time.perf_counter()
 data=dict(ready=now,setup=now-t,modules=len(mod),new_modules=len(set(sys.modules)-mod))
 (home/'ready.json').write_text(json.dumps(data))
if __name__=='__main__' and len(sys.argv)>1:
 snapshot(Path(sys.argv[1]));sys.exit(0)
def measure(tmp):
 a=Adapter(E/'GPU_RECON_4090',REF,tmp,'off')
 ctx=GeometryContext()
 args=sys.argv.copy();cwd=os.getcwd();paths=sys.path.copy()
 prime_geometry(tmp,Path(a.fixed[0]),a.fixed[1:],ctx)
 ctx.restore();sys.argv=args;os.chdir(cwd);sys.path[:]=paths
 out=[]
 for k in range(4):
  for name in (['inherit','fresh'] if k%2==0 else ['fresh','inherit']):
   p=tmp/f'{name}{k}';p.mkdir()
   assert len(list(Path('/proc/self/task').iterdir()))==1
   t=time.perf_counter()
   if name=='inherit':
    pid=os.fork()
    if pid==0:
     try:snapshot(p)
     except BaseException:
      import traceback
      traceback.print_exc();os._exit(1)
     os._exit(0)
    assert os.waitpid(pid,0)[1]==0
   else:
    subprocess.run([sys.executable,'-Bu',str(Path(__file__).resolve()),str(p)],check=True,timeout=45)
   rec=json.loads((p/'ready.json').read_bytes())
   rec.update(mode=name,pair=k,elapsed=rec['ready']-t)
   print(rec,flush=True);out.append(rec)
 (B/'raw/d4-control.json').write_text(json.dumps(out,indent=1))
if __name__=='__main__':
 assert not os.environ.get('CUDA_VISIBLE_DEVICES')
 os.sched_setaffinity(0,{10})
 with tempfile.TemporaryDirectory(dir=B/'raw') as tmp:measure(Path(tmp))
