from pathlib import Path
import sys,os,json,re,time
B=Path(__file__).resolve().parents[1];E=B.parent;R=E.parent;ref=B.parents[3]/'slices-inverse-generation'
def measure(stage):
 sys.path.insert(0,str(E/'innovation2-wave7/src'))
 from prime_worker import GeometryContext,prime_geometry,prelude
 from pipeline_adapter import Adapter
 import tempfile
 with tempfile.TemporaryDirectory(dir=B/'raw') as tmp:
  tmp=Path(tmp);s=E/'GPU_RECON_4090'
  if stage=='b3':
   a=Adapter(s,ref,tmp,'off')
   prime_geometry(tmp,Path(a.fixed[0]),a.fixed[1:],GeometryContext())
  else:
   w=s/'source/select_d4.py'
   sys.argv=[str(w),str(ref/'.rebuild_local/local-candidate-pool.py'),str(ref/'local_runs/run-fetch-resumed/assets/SLICES-v4.0.2'),str(tmp/'demo'),'--select','3']
   exec(prelude(w,'metrics111.D',True),{'__file__':str(w),'__name__':'__main__'})
def parse(path):
 t={}
 for s in path.read_text().splitlines():
  m=re.fullmatch(r'import time:\s+(\d+)\s+\|\s+\d+\s+\|\s+(\S+)',s)
  if m:t[m[2]]=int(m[1])
 return t
def main():
 if len(sys.argv)>1:return measure(sys.argv[1])
 a,b=[parse(B/f'logs/{k}.imports') for k in ['b3','d4']]
 common=sorted(a.keys()&b.keys())
 t=time.perf_counter()
 for _ in range(4):
  p=os.fork()
  if not p:os._exit(0)
  os.waitpid(p,0)
 cost=(time.perf_counter()-t)/4
 assert 'pymatgen.core' in common
 overlap=[(n,b[n]) for n in common if not n.startswith('_frozen_importlib')]
 data=dict(overlap=overlap,fork_seconds=cost)
 print('common',len(overlap),'s',sum(v for _,v in overlap)*1e-6)
 (B/'config/import-costs.json').write_text(json.dumps(data))
if __name__=='__main__':main()
