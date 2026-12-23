"""Offline reproduction from measured logs and manifests. Only standard Python >=3.10."""
from pathlib import Path
from collections import Counter,defaultdict
import math,csv,hashlib,json
if not __debug__:raise RuntimeError('Enable assertions')
B=Path(__file__).resolve().parents[1];R=B/'raw';Z=B/'results';C=B/'config'
def read(p):return json.loads(p.read_bytes())
def rows(p):
 with p.open() as f:return list(csv.DictReader(f))
def sha(b):return hashlib.sha256(b).hexdigest()
cfg=read(C/'protocol.json')
for path in C.glob('*.sha256'):
 for line in path.read_text().splitlines():
  h,n=line.split('  ',1)
  if not n.startswith('../'):assert sha((B/n).read_bytes())==h,n
assert (C/'schedule.txt').read_bytes()==(B/'logs/schedule.log').read_bytes()
weights={(x['arm'],x['seed']):x['sha'] for x in rows(Z/'weights.csv')}
assert len(weights)==8 and len(rows(Z/'trace_match.csv'))==144 and sum(int(t['matches']) for t in rows(Z/'trace_match.csv'))==864
assert read(Z/'calibration.json')['status']=='OPEN'
items=rows(B/'data/panel.csv');assert len(set(t['target'] for t in items))==len(set(t['formula'] for t in items))==48
runs=(C/'schedule.txt').read_text().splitlines()
assert len(runs)==60==len(set(runs))
acc={a:Counter() for a in cfg['arms']};seed=Counter();cifs=0;cases=set();checks=Counter()
for line in runs:
 b,k,s,tape,a=line.split()
 assert (a,b,k) not in cases;cases.add((a,b,k))
 assert int(s)==cfg['seeds'][int(k)] and int(tape)==read(C/'roster_manifest.json')['blocks'][b]['trials'][int(k)]
 p=R/f'live-{b}-{k}-{a}';g=Path(str(p)+'-generate');rt=read(p/'runtime.json')
 assert read(p/'generation_process.json')['returncode']==0 and rt['arm']=='b3' and rt['workers']==6
 origin=read(g/'results.json');assert '4090' in origin['device'] and origin['arm']==a
 if a=='A0':
  assert origin['weights']['mattergpt-p115-mle-seed9301-step2000.pt']=='f3714a035ae043cdc678cd1d0579df5e3428f235eb08acc64dcdc170bb14d191'
 else:
  name='A3' if a=='A3m' else a
  assert origin['weights']=={f'{name}-{s}.pt':weights[name,s]}
 u=acc[a];ends=[]
 for i,target in enumerate(read(C/f'roster-{b}.json')):
  pool=p/f'pool_{i:03d}';ev=read(pool/'evaluation_runtime.json');ledger=read(g/f'proposal-ledger/{i:03d}.json')
  proposals=ledger['proposals'];jobs=read(pool/'queue.json');assert len(proposals)==6 and len(jobs)==3
  for v in proposals:
   assert v['sampling_seed']==int(tape)+i and v['target_id']==target['structure_group'] and v['native_parse']==(v['native_bool'] and v['c2'])
   for f in ['native_parse','raw_valid','eligible','c2']:u[f]+=v[f]
   u['proposals']+=1
  for j,z in enumerate(jobs):
   u['slots']+=1
   assert z['slices']==proposals[ledger['selected'][j]]['slices']
   draw=pool/f'draw-{j:03d}';r=read(pool/f'draw-{j:03d}.runtime.json')
   assert r['returncode']==0
   checks[r['outcome']]+=1
   if z['native_parse']:
    rec=read(draw/'receipt.json');assert rec['arm']=='b3' and rec['input_sha256']==sha(z['slices'].encode())
    u['b3_calls']+=1
   else:assert r['outcome']=='GENERATION_FILTER'
  if ev['status']=='NO_RECONSTRUCTED_CIF':
   assert not any(x['geometry']['valid'] for x in read(pool/'evaluation/work/endpoint_records.json'))
   ends.append(ev['end']);continue
  assert ev['status']=='DELIVERED'
  pkt=read(pool/'pools.json')[0];rr=pkt['rows'];d4=read(pool/'pipeline_result.json')['pools'][0]
  ends.append(d4['delivered']);nn=len({t['e3'] for t in rr if t['valid']})
  assert d4['unique_reasonable']==nn==d4['selected_unique'] and d4['reasonable_cifs']==sum(t['valid'] for t in rr)
  seed[a,s]+=nn;u['unique']+=nn
  for j,v in enumerate(rr):
   if not v['valid']:continue
   assert v['composition_match'] and v['cif_sha']==sha((pool/f'draw-{j:03d}/p96/structures/0000.cif').read_bytes())
   e=abs(v['eform']-target['property'])<=.35;gap=abs(v['gap']-target['gap'])<=.50
   assert (e,gap,e and gap)==(v['eform_hit'],v['gap_hit'],v['joint'])
   u.update(dict(reasonable=1,energy=e,gap=gap,joint=e and gap))
   for l in range(j):
    if v['fingerprint'] and rr[l]['valid'] and rr[l]['fingerprint']:
     u['dist_sum']+=pkt['distance'][l][j];u['dist_n']+=1
 assert len(ends)==8
 u['cold']+=max(ends)-rt['start']
for a,x in acc.items():
 assert x['slots']==288 and x['proposals']==576
 x['rate']=60*x['unique']/x['cold'];x['distance']=x['dist_sum']/x['dist_n']
 t=next(z for z in rows(Z/'summary.csv') if z['arm']==a)
 assert all(math.isclose(float(t[q]),v,abs_tol=1e-8) for q,v in x.items())
 print(a,x['native_parse'],x['reasonable'],x['unique'],round(x['rate'],4))
control=max(cfg['control'],key=lambda a:(acc[a]['unique'],acc[a]['rate'],a))
x=acc['A3'];y=acc[control]
need=int(math.ceil(105*y['unique']/100))
flags={f:x[f]>=y[f] for f in ['raw_valid','native_parse','reasonable','unique','energy','gap','joint','distance']}
flags.update(gain=y['unique']>0 and x['unique']>=need,rate=y['rate']>0 and x['rate']>=.95*y['rate'])
for a in {control,'A2','A3m'}:
 for sd in cfg['seeds']:flags[f'positive_vs_{a}_{sd}']=seed['A3',str(sd)]>seed[a,str(sd)]
v=read(Z/'decision.json')
assert v['gates']==flags and v['control']==control and v['required']==need and v['outcomes']==checks and v['decision']==('GO' if all(flags.values()) else 'STOP')
for a in ('A0','A2','A1g','A3m'):
 changes=[t for t in rows(Z/'e3_changes.csv') if t['control']==a]
 assert len(changes)==96 and sum(int(t['added'])-int(t['lost']) for t in changes)==x['unique']-acc[a]['unique']
print('PASS',v)
