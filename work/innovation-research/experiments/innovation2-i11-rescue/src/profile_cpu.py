"""Profile explicit import callsites of active CPU stages. All data from historical dev cases."""
import sys,os,tempfile,time,builtins,json,hashlib
from pathlib import Path
B=Path(__file__).resolve().parents[1];E=B.parent;ref=B.parents[3]/'slices-inverse-generation'
stage,mode=sys.argv[1:3]
sys.path[:0]=[str(E/'innovation2-wave7/src'),str(E/'innovation2-wave2/src'),str(E/'innovation2-batch03/I11')]
if stage=='geom':
 from prime_worker import GeometryContext, prime_geometry
 from pipeline_adapter import Adapter
else:
 import resident_proxy as rp
resource=dict(upstream=ref/'local_runs/run-fetch-resumed/assets/SLICES-v4.0.2',model_l=next(ref.glob('recovery_assets/restored/experiments/P407_*/runtime/nequip/NequIP-OAM-L-*.pth')),evaluators=next(ref.glob('recovery_assets/extracted/supplement/d4-alignn-*/experiments/P76_*/evaluators')))
events=[]
def trace(name,globals=None,locals=None,fromlist=(),level=0):
 caller=(globals or {}).get('__name__') or ''
 if not level and caller.split('.')[0] in ('slices','torchmetrics','jarvis','alignn','benchmark','proxy97','property111','properties110','alignn_eval','pymatgen','nequip'):
  tick=time.perf_counter_ns()
  out=old(name,globals,locals,fromlist,level)
  events.append([caller,name,list(fromlist or ()),(time.perf_counter_ns()-tick)/1e6,(globals or {}).get('__file__','')])
  return out
 return old(name,globals,locals,fromlist,level)
def main(tmp):
 global old
 old=builtins.__import__
 begin=time.perf_counter()
 if mode=='trace':builtins.__import__=trace
 else:
  from importer import apply
  ev,old=apply(stage,mode)
 try:
  if stage=='geom':
   a=Adapter(E/'GPU_RECON_4090',ref,tmp,'off')
   ctx=GeometryContext()
   prime_geometry(tmp,Path(a.fixed[0]),a.fixed[1:],ctx)
  else:
   pred=rp.setup(ref/'.rebuild_local/local-candidate-pool.py',stage,tmp,resource)
 finally:builtins.__import__=old
 if stage=='p0':
  from energy import specialize
  pred=specialize(pred)
 stats=dict(stage=stage,mode=mode,cold=time.perf_counter()-begin,loaded=[n for n in ('matplotlib.pyplot','sklearn','torchmetrics','pandas','matplotlib','ase.neighborlist','scipy.optimize','nequip') if n in sys.modules])
 if mode=='trace':
  stats.update(trace=events)
 elif mode.startswith('test'):pass
 elif stage=='geom':
  # Re-run only from the persisted input of the relaxation, not generation or B3 optimization.
  from neighbor_guard import install
  import numpy as np
  from pymatgen.core import Structure
  import resource as ru
  driver=ctx.geometry.original
  folder=B/'raw'/('restore-'+mode)
  for d in ('structures','worker_logs'):(folder/d).mkdir(parents=True,exist_ok=True)
  driver.OUT=folder
  install(driver,folder)
  snap=E/'innovation2-batch04/raw/live-formal-a-0-six/pool_000'
  q=json.loads((snap/'queue.json').read_bytes());checks=[]
  for j in (0,1,2):
   s=Structure.from_dict(json.loads((snap/f'draw-{j:03d}/before_relax.json').read_bytes()))
   dec=driver.DECODER
   def post():
    result,energy=dec.relax(s)
    return [s,s,result],energy
   dec.to_structures=post
   row=driver.calculate(dict(candidate_id=j,slices=q[j]['slices'],decode_this=True))
   assert row['full_reconstruction'] and row['reasonable']==(j!=1),row
   z=folder/f'structures/{j:04d}.cif';sha=hashlib.sha256(z.read_bytes()).hexdigest()
   if j!=1:
    assert z.read_bytes()==(snap/f'draw-{j:03d}/p96/structures/0000.cif').read_bytes()
   checks.append(dict(index=j,cif_sha=sha,**{k:row[k] for k in ['reasonable','minimum_periodic_distance_A','lattice_condition','collision','wall_s']}))
  stats.update(checks=checks,peak_kib=ru.getrusage(ru.RUSAGE_SELF).ru_maxrss)
 else:
  n=0
  for q in sorted((E/'innovation2-batch04/raw').glob('live-dev-*-six/pool_*/evaluation/work/endpoint_records.json')):
   rows=[r['geometry'] for r in json.loads(q.read_bytes()) if r['geometry']['valid']]
   if not rows:continue
   prev=[json.loads(v) for v in (q.parent/stage/'predictions.jsonl').read_text().splitlines()]
   for g,b in zip(rows,prev,strict=True):
    y=pred(g)
    assert all(y[k]==b[k] and b[k] is not None for k in (('P0',) if stage=='p0' else ('gap','eform','identity')))
    n+=1
  stats.update(checks=n)
 if mode!='trace':stats.update(events=ev)
 (B/f'raw/profile-{stage}-{mode}.json').write_text(json.dumps(stats,indent=1))
 print(stage,mode,stats['cold'],stats['loaded'],flush=True)
with tempfile.TemporaryDirectory(dir=B/'raw') as t:main(Path(t))
