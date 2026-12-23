"""Extra CPU attribution on older development structures only. No OAM training or B3."""
import tempfile,json,sys,inspect,hashlib,time,statistics,random,os
from pathlib import Path
B=Path(__file__).resolve().parents[1];E=B.parent;ref=B.parents[3]/'slices-inverse-generation'
sys.path[:0]=[str(E/'innovation2-wave2/src'),str(E/'innovation2-batch03/I11')]
import resident_proxy as rp
def read(p):return json.loads(p.read_bytes())
def main(tmp):
 path=next(ref.glob('recovery_assets/restored/experiments/P407_*/runtime/nequip/NequIP-OAM-L-*.pth'))
 resource=dict(upstream=ref/'local_runs/run-fetch-resumed/assets/SLICES-v4.0.2',model_l=path,evaluators=next(ref.glob('recovery_assets/extracted/supplement/d4-alignn-*/experiments/P76_*/evaluators')))
 cases=[]
 for p in sorted((E/'innovation2-i11-rescue/raw').glob('live-dev-*-six/pool_*/evaluation/work/endpoint_records.json')):
  pred=p.parent/'p0/predictions.jsonl'
  if not pred.exists():continue
  for g,r in zip([x['geometry'] for x in read(p) if x['geometry']['valid']],map(json.loads,pred.read_text().splitlines()),strict=True):
   if r['P0'] is not None:cases.append((g,r['P0']))
 rng=random.Random(903152);rng.shuffle(cases)
 samples=[];seen=set()
 for g,p0 in cases:
  key=g['structure_sha256']
  if key not in seen:seen.add(key);samples.append((g,p0))
  if len(samples)==24:break
 assert len(samples)==24
 f=rp.setup(ref/'.rebuild_local/local-candidate-pool.py','p0',tmp,resource)
 import torch,proxy97,energy
 c=inspect.getclosurevars(proxy97.predict).nonlocals['calculator']
 assert hashlib.sha256(path.read_bytes()).hexdigest()==proxy97.identity
 old=c.call_model
 graph=torch.jit.load(str(path),map_location='cpu').eval()
 src=graph.model.code
 (B/'raw/energy-graph.txt').write_text(src)
 has=hasattr(graph.model,'do_derivatives') and 'do_derivatives' in src
 keys=set(graph.model_input_fields)
 def model_call(net):
  def wrapped(data):
   assert 'pos' in data and 'cell' in data and 'edge_vectors' not in data and ('batch' not in data or int(data['batch'].max())==0)
   data={k:v for k,v in data.items() if k in keys}
   data['cell']=data['cell'].view(-1,3,3)
   with torch.no_grad():return {'total_energy':net(data)['total_energy']}
  return wrapped
 methods={'full':old,'func':model_call(graph.model.func.eval())}
 print('version',torch.__version__, 'model',type(c.model), 'nested',hasattr(c.model,'model'),hasattr(getattr(c.model,'model',None),'func'), 'flag',has,flush=True)
 try:
  start=time.perf_counter()
  g1=torch.jit.load(str(path),map_location='cpu').eval()
  net=torch.jit.optimize_for_inference(g1.model.func.eval())
  print('opt_setup',time.perf_counter()-start,flush=True)
  methods['jitopt']=model_call(net)
 except Exception as e:print('jitopt failed',repr(e),flush=True)
 if has:
  # Same short circuit as the installed ForceStressOutput on an isolated in-memory copy.
  alt=torch.jit.load(str(path),map_location='cpu').eval()
  alt.model.do_derivatives=False
  methods['flag']=model_call(alt.model)
 energy.specialize(f)
 methods['specialized']=c.call_model
 def run(mode,g,refval):
  c.reset();calls=[]
  def logged(data):
   calls.append(1)
   return methods[mode](data)
  c.call_model=logged
  start=time.perf_counter();r=f(g);t=time.perf_counter()-start
  return dict(mode=mode,structure=g['structure_sha256'],ref=refval,pred=r.get('P0'),equal=r.get('P0')==refval,calls=len(calls),time=t)
 rows=[];warm=[]
 for m in list(methods):
  for g,truth in samples[:3]:
   w=run(m,g,truth);warm.append(w)
   if not w['equal'] or w['calls']!=1:
    if m in ('flag','jitopt'):print('warm failed',m,w);del methods[m];break
    assert False,w
 modes=list(methods)
 for k in range(3):
  order=list(range(len(samples)));rng.shuffle(order)
  for j,i in enumerate(order):
   shift=(j+k)%len(modes);seq=modes[shift:]+modes[:shift]
   for m in seq:
    a=run(m,*samples[i]);rows.append(dict(seed_round=k,case=i,**a))
 c.call_model=old
 totals={m:[sum(r['time'] for r in rows if r['seed_round']==k and r['mode']==m) for k in range(3)] for m in modes}
 report=dict(hash=proxy97.identity,flag_present=has,totals=totals,median={m:statistics.median(v) for m,v in totals.items()},warm=warm,rows=rows)
 (B/'raw/p0-control.json').write_text(json.dumps(report,indent=1))
 print('flag_present',has,'totals',totals,'exact',sum(a['equal'] and a['calls']==1 for a in rows),'/',len(rows))
 print('mismatch',[(a['mode'],a['ref'],a['pred']) for a in rows if not a['equal']][:4])
with tempfile.TemporaryDirectory(dir=B/'raw') as folder:main(Path(folder))

