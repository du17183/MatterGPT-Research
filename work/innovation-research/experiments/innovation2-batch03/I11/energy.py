from pathlib import Path
import json,sys,os,time,inspect
B=Path(__file__).resolve().parents[1];E=B.parent;ref=B.parents[3]/'slices-inverse-generation'
def specialize(fn):
 import torch,proxy97
 c=inspect.getclosurevars(proxy97.predict).nonlocals['calculator']
 old=c.call_model;graph=c.model
 from nequip.integrations.ase import NequIPCalculator
 assert type(c)==NequIPCalculator
 path=next(ref.glob('recovery_assets/restored/experiments/P407_*/runtime/nequip/NequIP-OAM-L-*.pth'))
 import hashlib
 assert hashlib.sha256(path.read_bytes()).hexdigest()==proxy97.identity
 graph=torch.jit.load(str(path),map_location='cpu').eval()
 assert 'grad(' in graph.model.code
 core=torch.jit.freeze(graph.model.func.eval())
 keys=set(graph.model_input_fields)
 def call(data):
  if 'pos' not in data or 'cell' not in data or 'edge_vectors' in data or ('batch' in data and int(data['batch'].max())>0):return old(data)
  data={k:v for k,v in data.items() if k in keys}
  data['cell']=data['cell'].view(-1,3,3)
  with torch.no_grad():
   out=core(data)
   return {'total_energy':out['total_energy']}
 c.call_model=call
 return fn
def test():
 import tempfile
 sys.path[:0]=[str(E/'innovation2-wave2/src')]
 import resident_proxy as rp
 resources=dict(upstream=ref/'local_runs/run-fetch-resumed/assets/SLICES-v4.0.2',model_l=next(ref.glob('recovery_assets/restored/experiments/P407_*/runtime/nequip/NequIP-OAM-L-*.pth')),evaluators=next(ref.glob('recovery_assets/extracted/supplement/d4-alignn-*/experiments/P76_*/evaluators')))
 rows=[]
 for f in sorted((E/'innovation2-batch02/raw').glob('live-dev-*-six/pool_*/evaluation/work/endpoint_records.json')):
  if not (f.parent/"p0/predictions.jsonl").exists():
   assert not any(r["geometry"]["valid"] for r in json.loads(f.read_bytes()));continue
  baseline=[json.loads(s) for s in (f.parent/'p0/predictions.jsonl').read_text().splitlines()]
  for r,t in zip([r for r in json.loads(f.read_bytes()) if r['geometry']['valid']],baseline,strict=True):
   rows.append((r['geometry'],t))
 with tempfile.TemporaryDirectory(dir=B/'raw') as tmp:
  fn=rp.setup(ref/'.rebuild_local/local-candidate-pool.py','p0',Path(tmp),resources)
  fn=specialize(fn);stats=[]
  for r,t in rows:
   start=time.perf_counter();x=fn(r);elapsed=time.perf_counter()-start
   if x['P0'] is None:raise RuntimeError(x['P0_error'])
   stats.append(dict(structure=r['structure_sha256'],ref=t['P0'],actual=x['P0'],same=float(x['P0']).hex()==float(t['P0']).hex(),wall=elapsed,old=t['wall_s']))
   if len(stats)==1:print(stats[0],flush=True)
 Path(B/'raw/energy-audit.json').write_text(json.dumps(stats,indent=1))
 print('exact',len(stats),sum(t['same'] for t in stats))
if __name__=='__main__':test()
