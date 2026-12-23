from pathlib import Path
from switches import bits,loader,engine
import sys,json,hashlib,csv,statistics as st,math,random
B=Path(__file__).resolve().parents[1];E=B.parent;A=B/'raw'
sys.path.insert(0,str(E/'innovation2-cross-wave37/src'))
from audit_live import reference as ref
read=ref.read
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=1,allow_nan=False)+'\n')
def rosters():return read(B/'config/live-seal.json')['rosters']
def canonical(pool):
 if (pool/'pools.json').exists():
  panel=read(pool/'pools.json')[0]
  seen=[{k:t.get(k) for k in ['id','valid','geom_sha','standard_sha','cif_sha','P0','eform','gap','e3','eform_hit','gap_hit','joint']} for t in panel['rows']]
  delivered=read(pool/'pipeline_result.json')['pools'][0]
  return seen,delivered['selected_ids'],panel['distance']
 return [],[],[]
def root(block,k,n):return A/f'live-{block}-{k}-{n}'
def arm(block,k,n,verify=True):
 p=root(block,k,n);r=rosters()[block];N=r['count'];g=p.with_name(p.name+'-generate')
 run=read(p/'runtime.json');origin=read(g/'results.json')
 assert (run['workers'],run['pool_count'],run['arm'])==(r['workers'],N,'b3') and 'RTX 4090' in origin['device']
 m=origin['measurements'];assert len(m)==N
 weights=read(E/'innovation2-batch04/raw/features.json')['hashes']
 weights.pop('mattergpt-p115-mle-seed9301-step2000.pt')
 for line in (B.parents[3]/'slices-inverse-generation/local_runs/run-fetch-resumed/assets/weights/SHA256SUMS').read_text().splitlines():
  digest,name=line.split()
  if str(r['checkpoint']) in name:weights[name]=digest
 assert len(weights)==3 and origin['weights']==weights
 outputs=[ref.score(p/f'pool_{i:03d}') for i in range(N)]
 finish=max(t['end'] for t in outputs if t['end'] is not None)
 total=dict(seconds=finish-run['start'],**{key:sum(t[key] for t in outputs) for key in ('valid','unique','joint')})
 total['rate']=60*total['unique']/total['seconds']
 items=[]
 for i in range(N):
  pool=p/f'pool_{i:03d}'; req=read(pool/'queue.json'); assert len(req)==3
  rows=read(pool/'pools.json')[0]['rows'] if (pool/'pools.json').exists() else []
  sub=ref.score(pool)
  ledger=g/f'proposal-ledger/{i:03d}.json'
  v=read(ledger)['proposals'] if n!='fixed' else req
  assert len(v)==(3 if n=='fixed' else 6)
  d4,p0,clip=bits(n)
  assert (p/'resident_workers/shared/shared-d4.json').is_file()==d4
  if d4:
   ready=read(p/'resident_workers/shared/shared-d4.json')
   ev=read(pool/'evaluation_runtime.json')
   if ev['status']=='DELIVERED':assert ev['d4']['worker_pid']==ready['pid']
  assert (p/'p0-resident/worker-1/energy-only.txt').is_file()==p0
  for name in ('p0','alignn'):
   probe=read(p/f'{name}-resident/worker-1/deferred.json')
   if name=='p0':assert probe['engine']==engine(n) and probe['compile_s']>0
   assert probe['mode']==n and bool(probe['trace'])==(clip or loader(n)=='ordinary' and name=='alignn')
  guard=read(p/'resident_workers/shared/deferred.json')
  assert guard['mode']==n and guard['guard']
  assert bool(guard['trace'])==(clip or loader(n)=='ordinary')
  if n!='S0' and verify:
   base=root(block,k,'S0')
   assert canonical(pool)==canonical(base/pool.name),(n,k,block,i,"canonical mismatch")
   assert ref.compact_trace(v)==ref.compact_trace(read(base.with_name(base.name+'-generate')/ledger.parent.name/ledger.name)['proposals'])
  seed=rosters()[block]['seeds'][k%2]
  assert all(a['sampling_seed']==seed+i for a in v)
  for j,a in enumerate(v):
   assert a['draw']==j
  prepared=read(pool/'evaluation/work/endpoint_records.json')
  ntokens=sum(a['forward'] for a in v)
  prompt=len(v[0]['slices'].split())-v[0]['forward']+int(v[0]['status']=='EOS')+1
  times=[read(q) for q in pool.glob('draw-*.runtime.json')]
  items.append(dict(arm=n,block=block,k=k,i=i,target=req[0]['target_id'],tape=seed+i,**sub,
      eform=sum(bool(t.get('eform_hit')) and t['valid'] for t in rows),gap=sum(bool(t.get('gap_hit')) and t['valid'] for t in rows),
      reconstructed=sum(bool(t['geometry']['valid']) for t in prepared),native=sum(t['native_parse'] for t in v),proposals=len(v),
      tok=ntokens,steps=m[i]['launches']*8+prompt+1,gen=m[i]['wall_s'],capture=m[i]['capture_s'],b3=sum(t['end']-t['start'] for t in times),full=int(sub['unique']==3)))
 return items,dict(**total,**{q:sum(r[q] for r in items) for q in ('gap','eform','reconstructed','native','proposals','tok','steps','gen','capture','b3','full')},peak=m[-1].get('peak_allocated_bytes'))
