"""Recompute every gate from sealed logs. No GPU or reconstruction."""
from paths14 import *
import math
from itertools import combinations
sys.path.insert(0,str(E/'innovation2-routing-ablation/src'))
from pool_selection import choose
cfg=read(C/'protocol.json')
arms=cfg['live'];seeds=cfg['seeds']
manifest=read(C/'roster_manifest.json')
out=B/'results';out.mkdir(exist_ok=True)
slots=[]; pools=[]; blocks=[]; trials=[]; diag=[]; trainer=[]
keynum='proposals raw_valid c2 native_bool native_parse eligible duplicates overlong slots b3_calls reconstructed reasonable unique full energy gap joint joint_unique dist_sum dist_n forward lanes_forward tokens gen capture check b3 b3_inner b3_cpu d4 errors mismatch'.split()
def combine(items,block=False):
 r={k:sum(t[k] for t in items) for k in keynum}
 r.update(distance=r['dist_sum']/r['dist_n'] if r['dist_n'] else None)
 if block:
  r['cold']=sum(t['cold'] for t in items)
  r['rate']=60*r['unique']/r['cold']
 return r
def audit(block,k,seed,tape,a):
 base=dict(arm=a,block=block,k=k,seed=seed)
 p=R/f'live-{block}-{k}-{a}';g=Path(str(p)+'-generate')
 run=read(p/'runtime.json');origin=read(g/'results.json')
 assert (run['workers'],run['pool_count'],run['arm'])==(6,8,'b3') and 'RTX 4090' in origin['device'] and origin['arm']==a
 assert (p/'p0-resident/worker-1/energy-only.txt').exists()
 for sub in ['p0-resident/worker-1','alignn-resident/worker-1','resident_workers/shared']:
  dm=read(p/sub/'deferred.json');assert dm['mode']=='auto' and dm['trace']
 assert dm['guard']
 shared=read(p/'resident_workers/shared/shared-d4.json')
 if a!='A0':
  arm='A3' if a=='A3m' else a
  assert origin['weights']=={f'{arm}-{seed}.pt':read(R/f'train-{arm}-{seed}.json')['sha']}
 else:
  assert origin['weights']['mattergpt-p115-mle-seed9301-step2000.pt']=='f3714a035ae043cdc678cd1d0579df5e3428f235eb08acc64dcdc170bb14d191'
 spec=manifest['blocks'][str(block)]; assert seed==seeds[k] and tape==spec['trials'][k]
 roster=C/f'roster-{block}.json';assert sha(roster.read_bytes())==spec['sha']
 for i,(m,t) in enumerate(zip(origin['measurements'],read(roster),strict=True)):
  tag=t['structure_group']; sub=dict(**base,i=i,target=tag,tape=tape+i)
  path=p/f'pool_{i:03d}'
  req=read(path/'queue.json'); ledger=read(g/'proposal-ledger'/f'{i:03d}.json')
  v=ledger['proposals']
  assert m['seed']==tape+i and m['target']==tag and len(v)==6 and len(req)==3 and ledger['mode']=='s0n6g1'
  assert choose(v,3,True,True)==(v,ledger['selected'],ledger['counts'])
  for j,r in enumerate(v):
   assert r['target_id']==tag and r['draw']==j and r['sampling_seed']==tape+i
   assert r['native_parse']==(r['c2'] and r['native_bool'])
   assert r['condition']['formation_energy_per_atom']==t['property']
   trials.append(dict(**sub,j=j,**{q:r[q] for q in ['status','raw_valid','c2','native_bool','native_parse','eligible','components','winding_rank','kept_slot','tokens']},text_sha=sha(r['slices'])))
  ev=read(path/'evaluation_runtime.json')
  eps=read(path/'evaluation/work/endpoint_records.json')
  assert len(eps)==3
  if ev['status']=='DELIVERED':
   assert ev['d4']['worker_pid']==shared['pid']
   endpoint=read(path/'pipeline_result.json')['pools'][0];panel=read(path/'pools.json')[0]
   rec=read(path/'metric_receipt.json')
   assert endpoint['selected_unique']==endpoint['unique_reasonable'] and endpoint['target']==tag
   valid=endpoint['reasonable_cifs'];unique=endpoint['selected_unique'];end=endpoint['delivered']
   rr=panel['rows']; assert len(rr)==3 and all(r['composition_match'] for r in rr if r['valid'])
   assert valid==sum(r['valid'] for r in rr)
   distances=[panel['distance'][x][y] for x,y in combinations(range(3),2) if all(rr[n]['valid'] and rr[n]['fingerprint'] for n in (x,y))]
   assert all(np.isfinite(z) for z in distances)
   d4=end-ev['d4']['start']
  else:
   assert ev['status']=='NO_RECONSTRUCTED_CIF' and not any(w['geometry']['valid'] for w in eps)
   valid=unique=d4=0;end=None;rr=[{'valid':False}]*3;distances=[];rec={'errors':0,'composition_mismatch':0}
  b3=inner=cp=called=0
  for j,(job,row) in enumerate(zip(req,rr,strict=True)):
   ix=ledger['selected'][j]
   assert job['slices']==v[ix]['slices'] and job['proposal_index']==ix and job['reconstruction_seed']==tape+i+j
   clock=read(path/f'draw-{j:03d}.runtime.json')
   assert clock['returncode']==0 and clock['request']==job['request_id']
   b3+=clock['end']-clock['start']
   if job['native_parse']:
    r=read(path/f'draw-{j:03d}/receipt.json')
    assert r['arm']=='b3' and r['input_sha256']==sha(job['slices']) and r['case']==job['request_id']
    inner+=r['full_wall_s'];cp+=r['python_cpu_s'];called+=1
   else:assert clock['outcome']=='GENERATION_FILTER'
   if row['valid']:
    assert row['id']==job['request_id'] and row['target']==t['property'] and row['reference_gap']==t['gap']
    assert sha((path/f'draw-{j:03d}/p96/structures/0000.cif').read_bytes())==row['cif_sha']
   slots.append(dict(**sub,j=j,ix=ix,wall=clock['end']-clock['start'],outcome=clock['outcome'],**{u:row.get(u) for u in ['valid','e3','cif_sha','eform','gap','eform_hit','gap_hit','joint','fingerprint']}))
  hit=lambda field:sum(r['valid'] and bool(r[field]) for r in rr)
  pools.append(dict(**sub,proposals=6,**{q:sum(z[q] for z in v) for q in ['raw_valid','c2','native_bool','native_parse','eligible']},duplicates=ledger['counts']['native_strict_graph_duplicates'],overlong=sum(z['status']!='EOS' for z in v),
    slots=3,b3_calls=called,reconstructed=sum(bool(w['geometry']['valid']) for w in eps),reasonable=valid,unique=unique,full=int(unique==3),
    energy=hit('eform_hit'),gap=hit('gap_hit'),joint=hit('joint'),joint_unique=len({r['e3'] for r in rr if r['valid'] and r['joint']}),
    dist_sum=sum(distances),dist_n=len(distances),forward=m['batch_forward'],lanes_forward=m['batch_forward']*m['lanes'],tokens=sum(z['tokens'] for z in v),
    gen=m['wall_s'],capture=m['capture_s'],check=m['native_check_finished']-m['native_check_started'],b3=b3,b3_inner=inner,b3_cpu=cp,d4=d4,errors=rec['errors'],mismatch=rec['composition_mismatch'],delivered=end,finished=ev['end']))
 cold=max(t['delivered'] for t in pools[-8:] if t['delivered'] is not None)-run['start']
 b=combine(pools[-8:])
 blocks.append(dict(**base,**b,cold=cold,rate=60*b['unique']/cold,all_finish=max(t['finished'] for t in pools[-8:])-run['start'],peak=origin['peak'],ready=read(g/'model_ready.json')['ready']-run['start']))
for line in (C/'schedule.txt').read_text().splitlines():
 b,k,s,t,a=line.split();audit(int(b),int(k),int(s),int(t),a)
assert len(blocks)==36 and len(pools)==288 and len(slots)==864 and len(trials)==1728
assert len({(x['target'],x['k'],x['arm']) for x in pools})==288
summaries={}; byseed=[]
for arm in arms:
 same=[b for b in blocks if b['arm']==arm];assert len(same)==6
 summaries[arm]=dict(arm=arm,**combine(same,True),peak=max(x['peak'] for x in same))
 for s in seeds:
  byseed.append(dict(arm=arm,seed=s,**combine([x for x in same if x['seed']==s],True)))
for name,items in [('slots',slots),('pools',pools),('blocks',blocks),('proposals',trials),('summary',summaries.values()),('seeds',byseed)]:dumpcsv(out/(name+'.csv'),items)
control=max(['A1','A1g','A2'],key=lambda a:(summaries[a]['unique'],summaries[a]['rate'],a))
sec=summaries['A3'];ref=summaries[control];g=cfg['go']
def win(x,y,s):return next(t['unique'] for t in byseed if t['arm']==x and t['seed']==s)>next(t['unique'] for t in byseed if t['arm']==y and t['seed']==s)
gates=dict(gain=bool(ref['unique'] and sec['unique']>=ref['unique']*(1+g['gain_unique'])),rate=bool(ref['rate'] and sec['rate']>=g['rate_ratio']*ref['rate']),positive_vs_A2=all(win('A3','A2',s) for s in seeds),positive_vs_control=all(win('A3',control,s) for s in seeds),ablation=sec['unique']>summaries['A3m']['unique'],**{n:sec[n] is not None and ref[n] is not None and sec[n]>=ref[n] for n in ['reasonable','energy','gap','joint','distance']})
save(out/'decision.json',dict(control=control,required=math.ceil(ref['unique']*(1+g['gain_unique'])),gates=gates,decision='GO' if all(gates.values()) else 'STOP'))
print(read(out/'decision.json'))
# Composition resampling ties the two seeds. Throughput resamples 3 intact two-seed composition blocks.
rng=np.random.default_rng(149201)
def design(a,unit,data,keys):
 return np.asarray([[sum(x[k] for x in data if x[unit]==tag and x['arm']==a) for k in keys] for tag in sorted({x[unit] for x in data})],float)
ci=[];idx=rng.integers(24,size=(20000,24));bj=rng.integers(3,size=(20000,3))
for a in ('A3','A2'):
 for z in arms:
  if a==z:continue
  for field in ('unique','reasonable','energy','gap','joint','distance','rate'):
   f=field=='rate'
   def mat(name):
    if f:return design(name,'block',blocks,['unique','cold'])
    return design(name,'target',pools,['dist_sum','dist_n'] if field=='distance' else [field,'slots'])
   x,y=mat(a),mat(z)
   def ratio(u):return u[...,0]/u[...,1]
   def eff(x,y):return (ratio(x)/ratio(y)-1)*100 if f else (ratio(x)-ratio(y))*(1 if field=='distance' else 100)
   ix=bj if f else idx
   lo,hi=np.percentile(eff(x[ix].sum(1),y[ix].sum(1)),[2.5,97.5])
   winlose=(x[:,0]-y[:,0]) if field=='unique' else np.array([])
   ci.append(dict(arm=a,ref=z,field=field,effect=eff(x.sum(0),y.sum(0)),lo=lo,hi=hi,win=sum(winlose>0),tie=sum(winlose==0),loss=sum(winlose<0)))
dumpcsv(out/'paired.csv',ci)
for a in cfg['arms']:
 for s in seeds:
  st=read(R/f'train-{a}-{s}.json');hist=st.pop('history')
  assert st['sha']==sha((M/f'{a}-{s}.pt').read_bytes())
  trainer.append(dict(**st,start_val=hist[0]['val'],end_val=hist[-1]['val'],last_train=hist[-1]['loss'],best_step=min(hist,key=lambda z:z['val'])['step']))
dumpcsv(out/'training.csv',trainer)
if '--main' not in sys.argv:
 for a in arms[1:]:
  for s in seeds:
   dest=R/f'step-{a}-{s}';assert read(dest/'done.json')['arm']==a
   for n in cfg['steps_diagnostic']:
    data=[read(dest/f'val-{j}-{n}.json') for j in range(24)]
    v=[r for t in data for r in t['items']];assert len(v)==144
    diag.append(dict(arm=a,seed=s,steps=n,count=len(v),**{k:sum(z[k] for z in v) for k in ['raw_valid','c2','native_bool','native_parse']},eligible=sum(choose(t['items'],3,True,True)[2]['topology_eligible'] for t in data),gen=sum(t['stats']['wall_s'] for t in data)))
 dumpcsv(out/'steps.csv',diag)
print('Verified',len(blocks),'blocks',Counter(x['outcome'] for x in slots))
