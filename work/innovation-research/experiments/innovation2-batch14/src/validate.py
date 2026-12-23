"""Check the archived experiment with Python's standard library only."""
from pathlib import Path
from hashlib import sha256
import csv,json,math
from collections import Counter
B=Path(__file__).resolve().parents[1];R=B/'raw';C=B/'config';Z=B/'results'
def load(f):return json.loads(f.read_bytes())
def read(f):
 with f.open() as h:return list(csv.DictReader(h))
def digest(f):return sha256(f.read_bytes()).hexdigest()
def check(f):
 for line in f.read_text().splitlines():
  hx,path=line.split('  ',1)
  if not path.startswith('../'):assert digest(B/path)==hx,path
if not __debug__:raise RuntimeError('Assertions must be enabled')
for f in sorted(C.glob('*.sha256')):check(f)
d=load(C/'protocol.json');g=d['go']
clean=read(B/'data/clean.csv');assert len(clean)==19229
assert Counter(r['split'] for r in clean)==Counter(load(B/'data/dataset.json')['splits'])
for field in ('formula','material','group','cif_sha','z0'):
 assert len({r[field] for r in clean if r['split']!='unused'})==4512
for s in d['seeds']:
 trains=[load(R/f'train-{a}-{s}.json') for a in d['arms']]
 assert all(len({v[k] for v in trains})==1 for k in ['body_sha','order_sha','bits','pair_states'])
 for v in trains:
  assert v['steps']==4800 and v['examples']==153600 and digest(B/'models'/f"{v['arm']}-{s}.pt")==v['sha']
logs=[line.split() for line in (C/'schedule.txt').read_text().splitlines()]
assert len(logs)==36 and len({(x[0],x[1],x[4]) for x in logs})==36
agg={};seed={};allslots=0;calls=0
for a in d['live']:
 total=Counter()
 for b,k,s,tape,arm in logs:
  if arm!=a:continue
  assert int(s)==d['seeds'][int(k)]
  p=R/f'live-{b}-{k}-{a}';origin=load(p/'runtime.json');ready=load(p/'resident_workers/shared/shared-d4.json')
  assert origin['workers']==6 and origin['arm']=='b3'
  gen=R/(p.name+'-generate');run=load(gen/'results.json');assert '4090' in run['device']
  assert run['arm']==a and len(run['measurements'])==8
  if a!='A0':
   a0='A3' if a=='A3m' else a
   model=f'{a0}-{s}.pt';assert run['weights']=={model:digest(B/'models'/model)}
  else:assert run['weights']['mattergpt-p115-mle-seed9301-step2000.pt']=='f3714a035ae043cdc678cd1d0579df5e3428f235eb08acc64dcdc170bb14d191'
  finish=[]
  for i,tgt in enumerate(load(C/f'roster-{b}.json')):
   q=p/f'pool_{i:03d}';ledger=load(gen/f'proposal-ledger/{i:03d}.json');r=ledger['proposals']
   assert len(r)==6 and all(v['target_id']==tgt['structure_group'] and v['sampling_seed']==int(tape)+i for v in r)
   for f in ['c2','native_parse','raw_valid','eligible']:total[f]+=sum(v[f] for v in r)
   pool=load(q/'pools.json')[0];ev=load(q/'evaluation_runtime.json')
   assert ev['status']=='DELIVERED' and ready['pid']==ev['d4']['worker_pid']
   rows=pool['rows'];jobs=load(q/'queue.json')
   assert len(rows)==len(jobs)==3
   for j,(w,v) in enumerate(zip(rows,jobs)):
    allslots+=1
    assert v['slices']==r[ledger['selected'][j]]['slices']
    draw=q/f'draw-{j:03d}';rt=load(q/f'draw-{j:03d}.runtime.json')
    assert rt['returncode']==0
    if v['native_parse']:
     rec=load(draw/'receipt.json');calls+=1
     assert rec['arm']=='b3' and rec['input_sha256']==sha256(v['slices'].encode()).hexdigest()
    else:assert rt['outcome']=='GENERATION_FILTER'
    if w['valid']:
     assert w['composition_match'] and w['cif_sha']==digest(draw/'p96/structures/0000.cif')
     e=abs(w['eform']-tgt['property'])<=.35;gap=abs(w['gap']-tgt['gap'])<=.50
     assert (e,gap,e and gap)==(w['eform_hit'],w['gap_hit'],w['joint'])
     total.update(dict(reasonable=1,energy=e,gap=gap,joint=e and gap))
     for l in range(j):
      if w['fingerprint'] and rows[l]['fingerprint'] and rows[l]['valid']:
       total['dist_sum']+=pool['distance'][l][j];total['dist_n']+=1
   d4=load(q/'pipeline_result.json')['pools'][0]
   u=len({w['e3'] for w in rows if w['valid']})
   assert u==d4['selected_unique']==d4['unique_reasonable']
   assert sum(w['valid'] for w in rows)==d4['reasonable_cifs']
   finish.append(d4['delivered']);total['unique']+=u;seed[a,k]=seed.get((a,k),0)+u
  total['cold']+=max(finish)-origin['start']
 total['distance']=total['dist_sum']/total['dist_n'];total['rate']=60*total['unique']/total['cold']
 agg[a]=total
 record=next(x for x in read(Z/'summary.csv') if x['arm']==a)
 assert all(math.isclose(float(record[f]),value,abs_tol=1e-9) for f,value in total.items())
 print(a,total['native_parse'],total['reasonable'],total['unique'],round(total['rate'],4))
assert allslots==864 and calls==862
control=max(['A1','A1g','A2'],key=lambda a:(agg[a]['unique'],agg[a]['rate'],a))
x=agg['A3'];y=agg[control]
def positive(a):return all(seed['A3',k]>seed[a,k] for k in ('0','1'))
gates=dict(gain=x['unique']>=y['unique']*(1+g['gain_unique']),rate=x['rate']>=y['rate']*g['rate_ratio'],positive_vs_A2=positive('A2'),positive_vs_control=positive(control),ablation=x['unique']>agg['A3m']['unique'],**{k:x[k]>=y[k] for k in ('reasonable','energy','gap','joint','distance')})
verdict=dict(control=control,required=math.ceil(y['unique']*(1+g['gain_unique'])),gates=gates,decision='GO' if all(gates.values()) else 'STOP')
assert verdict==load(Z/'decision.json')
assert len(list(R.glob('step-*/val-*.json')))==720
print('PASS',allslots,calls,verdict)
