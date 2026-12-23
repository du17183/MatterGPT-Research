"""Recompute every gate from sealed logs. No GPU or reconstruction."""
from common15 import *
import math
from itertools import combinations
sys.path.insert(0,str(E/'innovation2-routing-ablation/src'))
from pool_selection import choose,structure
sys.path.insert(0,str(E/'innovation2-routing-diverse-select/src'))
from canonical_voltage import canonical
meta={t['target']:t for t in rows(F/'panel.csv')}
cfg=read(K/'protocol.json')
arms=cfg['arms'];seeds=cfg['seeds']
manifest=read(K/'roster_manifest.json')
out=Q/'results';out.mkdir(exist_ok=True)
slots=[]; pools=[]; blocks=[]; trials=[]; diag=[]; trainer=[]
keynum='proposals covered node_n node_ok graph_unique strict_unique multi_graphs raw_valid c2 native_bool native_parse eligible duplicates overlong slots b3_calls reconstructed reasonable unique full energy gap joint joint_unique dist_sum dist_n forward lanes_forward tokens gen capture check b3 b3_inner b3_cpu d4 errors mismatch'.split()
def combine(items,block=False):
 r={k:sum(t[k] for t in items) for k in keynum}
 r.update(distance=r['dist_sum']/r['dist_n'] if r['dist_n'] else None)
 if block:
  r['cold']=sum(t['cold'] for t in items)
  r['rate']=60*r['unique']/r['cold']
 return r
def audit(block,k,seed,tape,a):
 base=dict(arm=a,block=block,k=k,seed=seed)
 p=L/f'live-{block}-{k}-{a}';g=Path(str(p)+'-generate')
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
 roster=K/f'roster-{block}.json';assert sha(roster.read_bytes())==spec['sha']
 for i,(m,t) in enumerate(zip(origin['measurements'],read(roster),strict=True)):
  tag=t['structure_group']; sub=dict(**base,i=i,target=tag,tape=tape+i)
  path=p/f'pool_{i:03d}'
  req=read(path/'queue.json'); ledger=read(g/'proposal-ledger'/f'{i:03d}.json')
  v=ledger['proposals']
  assert m['seed']==tape+i and m['target']==tag and len(v)==6 and len(req)==3 and ledger['mode']=='s0n6g1'
  assert choose(v,3,True,True)==(v,ledger['selected'],ledger['counts'])
  canon=set();strict=set();covered=node_n=node_ok=multi=0
  for j,r in enumerate(v):
   assert r['target_id']==tag and r['draw']==j and r['sampling_seed']==tape+i
   assert r['native_parse']==(r['c2'] and r['native_bool'])
   assert r['condition']['formation_energy_per_atom']==t['property']
   words=r['slices'].split();head=t['raw'].split()[:-1];n=int(meta[tag]['n'])
   assert words[:len(head)]==head
   rest=words[len(head):];assert len(rest)%3==0
   actual=set();edges=set()
   for h in range(0,len(rest),3):
    u,w,vol=rest[h:h+3];u=int(u);w=int(w);assert 0<=u<n and 0<=w<n
    actual.update([u,w]);edges.add(norm(u,w,LABELS.index(vol)))
   node_n+=n;node_ok+=len(actual);covered+=int(len(actual)==n)
   mult=sum(q>1 for q in Counter((u,w) for u,w,z in edges).values());multi+=int(mult>0)
   graphid=''
   if r['native_parse']:
    key0=structure(words)[0]
    strict.add(key0);graphid=sha(repr(canonical(key0)));canon.add(graphid)
   trials.append(dict(**sub,j=j,n=n,missing=n-len(actual),multi_pairs=mult,edges=len(edges),graphid=graphid,**{q:r[q] for q in ['status','raw_valid','c2','native_bool','native_parse','eligible','components','winding_rank','kept_slot','tokens']},text_sha=sha(r['slices'])))
  ev=read(path/'evaluation_runtime.json')
  eps=read(path/'evaluation/work/endpoint_records.json')
  assert len(eps)==3
  if ev['status']=='DELIVERED':
   assert ev['d4']['worker_pid']==shared['pid']
   endpoint=read(path/'pipeline_result.json')['pools'][0];panel=read(path/'pools.json')[0]
   rec=read(path/'metric_receipt.json')
   assert endpoint['selected_unique']==endpoint['unique_reasonable'] and endpoint['target']==tag
   valid=endpoint['reasonable_cifs'];unique=endpoint['selected_unique'];end=endpoint['delivered']
   rr=panel['rows']; assert len(rr)==3 and all(r['composition_match'] for r in rr if r['valid']) and len({r['e3'] for r in rr if r['valid']})==unique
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
    assert row['eform_hit']==(abs(row['eform']-t['property'])<=0.35) and row['gap_hit']==(abs(row['gap']-t['gap'])<=0.50)
    assert row['joint']==(row['eform_hit'] and row['gap_hit'])
    assert row['id']==job['request_id'] and row['target']==t['property'] and row['reference_gap']==t['gap']
    assert sha((path/f'draw-{j:03d}/p96/structures/0000.cif').read_bytes())==row['cif_sha']
   slots.append(dict(**sub,j=j,ix=ix,wall=clock['end']-clock['start'],outcome=clock['outcome'],**{u:row.get(u) for u in ['valid','e3','cif_sha','eform','gap','eform_hit','gap_hit','joint','fingerprint']}))
  hit=lambda field:sum(r['valid'] and bool(r[field]) for r in rr)
  pools.append(dict(**sub,panel=meta[tag]['panel'],group=meta[tag]['group'],proxy=meta[tag]['proxy'],proposals=6,covered=covered,node_n=node_n,node_ok=node_ok,graph_unique=len(canon),strict_unique=len(strict),multi_graphs=multi,**{q:sum(z[q] for z in v) for q in ['raw_valid','c2','native_bool','native_parse','eligible']},duplicates=ledger['counts']['native_strict_graph_duplicates'],overlong=sum(z['status']!='EOS' for z in v),
    slots=3,b3_calls=called,reconstructed=sum(bool(w['geometry']['valid']) for w in eps),reasonable=valid,unique=unique,full=int(unique==3),
    energy=hit('eform_hit'),gap=hit('gap_hit'),joint=hit('joint'),joint_unique=len({r['e3'] for r in rr if r['valid'] and r['joint']}),
    dist_sum=sum(distances),dist_n=len(distances),forward=m['batch_forward'],lanes_forward=m['batch_forward']*m['lanes'],tokens=sum(z['tokens'] for z in v),
    gen=m['wall_s'],capture=m['capture_s'],check=m['native_check_finished']-m['native_check_started'],b3=b3,b3_inner=inner,b3_cpu=cp,d4=d4,errors=rec['errors'],mismatch=rec['composition_mismatch'],delivered=end,finished=ev['end']))
 cold=max(t['delivered'] if t['delivered'] is not None else t['finished'] for t in pools[-8:])-run['start']
 b=combine(pools[-8:])
 blocks.append(dict(**base,**b,cold=cold,rate=60*b['unique']/cold,all_finish=max(t['finished'] for t in pools[-8:])-run['start'],peak=origin['peak'],ready=read(g/'model_ready.json')['ready']-run['start']))
if __name__=='__main__':
 for line in (K/'schedule.txt').read_text().splitlines():
  b,k,s,t,a=line.split();audit(int(b),int(k),int(s),int(t),a)
 assert len(blocks)==60 and len(pools)==480 and len(slots)==1440 and len(trials)==2880
 assert len({(x['target'],x['k'],x['arm']) for x in pools})==480
 assert not any(x['mismatch'] for x in pools)
 # The original E3 predicate requires both directions. Reproduce each flagged asymmetric comparison.
 flags=[]
 for z in pools:
  if not z['errors']:continue
  import matches
  path=L/f"live-{z['block']}-{z['k']}-{z['arm']}"/f"pool_{z['i']:03d}"
  events=list(rows(path/'metric_errors.csv'))
  assert len(events)==z['errors'] and all(v['stage']=='one_direction_structure_match' for v in events)
  rs=read(path/'pools.json')[0]['rows'];m=matches.matcher()
  def st(j):return matches.Structure.from_dict(read(path/f'draw-{j:03d}/p96/structures/0000.json'))
  focus=[]
  for l,r in combinations(range(3),2):
   if not rs[l]['valid'] or not rs[r]['valid']:continue
   fwd,rev=m.fit(st(l),st(r)),m.fit(st(r),st(l))
   if fwd!=rev:focus.append(rs[r]['id'])
   assert (fwd and rev)==(rs[l]['e3']==rs[r]['e3'])
   flags.append(dict(arm=z['arm'],seed=z['seed'],target=z['target'],left=l,right=r,forward=fwd,reverse=rev,same=fwd and rev))
  assert sorted(focus)==sorted(v['record'] for v in events)
 if flags:dumpcsv(J/'metric_flags.csv',flags)
 summaries={};allrows=[]
 for arm in arms:
  same=[b for b in blocks if b['arm']==arm];assert len(same)==12
  summaries[arm]=dict(arm=arm,**combine(same,True),peak=max(x['peak'] for x in same))
  for s in ['both']+seeds:
   ok=lambda u:u['arm']==arm and (s=='both' or u['seed']==s)
   for group in ['all','reference','hard','simple','medium','binary_repeat','complex_multi','large','proxy_multi','proxy_repeat','proxy_large']:
    timed=group in ('all','reference','hard')
    if timed:subset=[x for x in blocks if ok(x) and (group=='all' or (x['block']<3)==(group=='reference'))]
    else:subset=[x for x in pools if ok(x) and (x['group']==group or x['proxy']=={'proxy_multi':'complex_multi','proxy_repeat':'binary_repeat','proxy_large':'large'}.get(group,'X'))]
    if not subset:continue
    res=combine(subset,timed)
    if not timed:res.update(cold=None,rate=None)
    allrows.append(dict(arm=arm,seed=s,group=group,**res))
 for name,items in [('slots',slots),('pools',pools),('blocks',blocks),('proposals',trials),('summary',summaries.values()),('strata',allrows)]:dumpcsv(out/(name+'.csv'),items)
 control=max(cfg['control'],key=lambda a:(summaries[a]['unique'],summaries[a]['rate'],a))
 x=summaries['A3'];y=summaries[control];need=(105*y['unique']+99)//100
 gates={q:x[q] is not None and y[q] is not None and x[q]>=y[q] for q in ['raw_valid','native_parse','reasonable','unique','energy','gap','joint','distance']}
 gates.update(gain=y['unique']>0 and x['unique']>=need,rate=y['rate']>0 and x['rate']>=.95*y['rate'])
 for a in set([control,'A2','A3m']):
  for s in seeds:
   by={z['arm']:z['unique'] for z in allrows if z['group']=='all' and z['seed']==s}
   gates[f'positive_vs_{a}_{s}']=by['A3']>by[a]
 gates=dict(sorted(gates.items()))
 save(out/'decision.json',dict(control=control,required=need,maximum=x['slots'],ceiling=need>x['slots'],gates=gates,decision='GO' if all(gates.values()) else 'STOP',outcomes=Counter(r['outcome'] for r in slots),undelivered=sum(r['delivered'] is None for r in pools)))
 print(read(out/'decision.json'))
