"""Post-hoc CPU attribution on prior B2 structures. No model selection and no reconstruction."""
from energy import *
import tempfile,random,statistics
def rows():
 output=[]
 for f in sorted((E/'innovation2-batch02/raw').glob('live-dev-*-six/pool_*/evaluation/work/endpoint_records.json')):
  active=[i['geometry'] for i in json.loads(f.read_bytes()) if i['geometry']['valid']]
  if not active:continue
  baseline=[json.loads(s) for s in (f.parent/'p0/predictions.jsonl').read_text().splitlines()]
  for g,t in zip(active,baseline,strict=True):output.append((g,t['P0']))
 return output
def run():
 sys.path.insert(0,str(E/'innovation2-wave2/src'))
 import resident_proxy as rp
 import torch
 path=next(ref.glob('recovery_assets/restored/experiments/P407_*/runtime/nequip/NequIP-OAM-L-*.pth'))
 resource=dict(upstream=ref/'local_runs/run-fetch-resumed/assets/SLICES-v4.0.2',model_l=path,evaluators=next(ref.glob('recovery_assets/extracted/supplement/d4-alignn-*/experiments/P76_*/evaluators')))
 graph=torch.jit.load(str(path),map_location='cpu').eval()
 visible=hasattr(graph.model,'do_derivatives')
 direct=torch.jit.freeze(graph.model.func.eval())
 keys=set(graph.model_input_fields)
 data=rows();stats=[]
 with tempfile.TemporaryDirectory(dir=B/'raw') as tmp:
  t=time.perf_counter()
  fn=rp.setup(ref/'.rebuild_local/local-candidate-pool.py','p0',Path(tmp),resource)
  load=time.perf_counter()-t
  import proxy97
  c=inspect.getclosurevars(proxy97.predict).nonlocals['calculator']
  old=c.call_model
  t=time.perf_counter();specialize(fn);elapsed=time.perf_counter()-t
  ours=c.call_model
  def stock(x):
   with torch.no_grad():return direct({k:v for k,v in x.items() if k in keys})
  calls={'full':old,'specialized':ours,'direct':stock}
  rng=random.Random(68191)
  for i,(g,z) in enumerate(data):
   order=list(calls);rng.shuffle(order)
   for name in order:
    c.call_model=calls[name];c.reset()
    t=time.perf_counter();y=fn(g);dur=time.perf_counter()-t
    stats.append(dict(index=i,sha=g['structure_sha256'],order=order,method=name,p0=y['P0'],reference=z,same=y['P0'] is not None and y['P0'].hex()==z.hex(),error=y.get('P0_error'),wall=dur))
  res={n:dict(n=len(data),same=sum(i['same'] for i in stats if i['method']==n),total_s=sum(i['wall'] for i in stats if i['method']==n),median_s=statistics.median(i['wall'] for i in stats if i['method']==n)) for n in calls}
  print(res)
  (B/'raw/p0-paired.json').write_text(json.dumps(dict(results=res,load_s=load,extra_setup_s=elapsed,has_do_derivatives=visible,stats=stats),indent=1))
if __name__=='__main__':run()
