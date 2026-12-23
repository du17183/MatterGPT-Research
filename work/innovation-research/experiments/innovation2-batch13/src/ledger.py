"""Use only completed direct pool queues. Recover the unselected ledger in B01-11 where present."""
from base13 import *
from concurrent.futures import ThreadPoolExecutor
import re
arms={};frozen={}
for i in range(1,12):
 name=f'innovation2-batch{i:02}'
 for key,a in read(E/name/'raw/blocks.json').items():
  for arm,stat in a.items():
   arms[name,'live-'+key.replace(':','-')+'-'+arm]=arm,key,stat
def poolitem(path):
 pf=path.parent; exp,_,run,pool,_=path.relative_to(E).parts
 evidence={}
 def get(f):
  s=f.read_bytes(); evidence[str(f.relative_to(E))]=sha(s);return json.loads(s)
 def skip(why):return [],[],dict(path=str(pf.relative_to(E)),status=why)
 complete=all((pf/f).exists() for f in ['pools.json','pipeline_result.json'])
 cohort='supplement'
 if exp.startswith('innovation2-batch'):
  if (exp,run) not in arms:return skip('not_in_blocks')
  a,k,stat=arms[exp,run]
  if exp.endswith('09') and a=='I18':return skip('B09_I18')
  cohort='dev_'+a if k.startswith('dev') and a in ['six','fixed'] else 'batch_other'
 elif exp.startswith('innovation2-q01'):cohort='Q01'
 elif exp=='innovation2-q07':cohort='Q07'
 if complete:
  out=get(pf/'pools.json')[0];res=get(pf/'pipeline_result.json')['pools'][0]
 elif (pf/'evaluation_runtime.json').is_file() and get(pf/'evaluation_runtime.json').get('status')=='NO_RECONSTRUCTED_CIF':
  ep=get(pf/'evaluation/work/endpoint_records.json')
  assert all(not z['geometry']['valid'] and not z['geometry']['cif'] for z in ep)
  out=dict(rows=[dict(id=z['request_id'],valid=0) for z in ep]);res=dict(selected_ids=[])
 else:return skip('no_endpoints')
 q=get(path)
 if any('draw' not in z or 'request_id' not in z for z in q):return skip('unkeyed_queue')
 byid={z['id']:z for z in out['rows']}
 ledger=pf.parent.parent/(run+'-generate')/'proposal-ledger'/(pool.split('_')[1]+'.json')
 if exp.startswith('innovation2-batch') and ledger.exists():
  l=get(ledger);cand=l['proposals'];selected=l['selected']
  assert len(selected)==len(q) and len(set(selected))==len(q)
  if not all(cand[i].get('slices')==z.get('slices') for i,z in zip(selected,q)):return skip('ledger_mismatch')
 else:cand=q;selected=list(range(len(q)))
 data=[]
 for i,x in enumerate(cand):
  s=x.get('slices') or ''; inputhash=sha(s)
  na=bool(x.get('native_parse'));slot=i in selected
  a=dict(cohort=cohort,exp=exp,run=run,pool=pool,idx=i,tid=x.get('target_id'),sha=inputhash,source_status=x.get('status'),native=int(na),slot=int(slot),request='',receipt=0,valid='UNKNOWN',d4='UNKNOWN',cpu_s='',wall_s='',endpoint='',solver='',status='',reason='',lift='',components='',lattice='')
  if slot:
   z=q[selected.index(i)];f=pf/f"draw-{z['draw']:03}"/'receipt.json'
   if not na and z['request_id'] in byid:
    assert not byid[z['request_id']]['valid']
    a.update(request=z['request_id'],valid=0,d4=int(z['request_id'] in res['selected_ids']),status='NATIVE_NOT_PASSED')
    data.append((a,s));continue
   if not f.exists() or z['request_id'] not in byid:return skip('no_direct_receipt')
   r=get(f);j=byid[z['request_id']]
   if r.get('arm')!='b3' or r.get('case')!=z['request_id'] or na!=bool(z.get('native_parse')):return skip('arm_or_id_mismatch')
   if na and (inputhash!=r.get('input_sha256') or z.get('status')!='EOS'):return skip('input_unverified')
   t=r.get('result') or {};dg=t.get('diagnostics') or {}
   a.update(request=z['request_id'],receipt=int(na),valid=int(bool(j['valid'])),d4=int(j['id'] in res['selected_ids']),cpu_s=r.get('python_cpu_s',''),wall_s=r.get('full_wall_s',''),endpoint=int(bool(t.get('geometry_endpoint'))),solver=int(bool(r.get('stages'))),status=t.get('status',''),reason=str(t.get('reason',''))[:250],lift=t.get('periodic_lift',''),components=len(t.get('components') or []),lattice=dg.get('legacy_lattice_return',dg.get('native_lattice_basis_status','')))
  data.append((a,s))
 return data,evidence.items(),dict(path=str(pf.relative_to(E)),status=cohort)
if __name__=='__main__':
 paths=sorted(E.glob('innovation2-*/raw/*/pool_*/queue.json'))
 print('queues',len(paths)); c=Counter();stats=[];seq={};wr=None
 with ThreadPoolExecutor(10) as pool,(R/'inputs.sha256').open('w') as ck,(R/'ledger.csv').open('w') as f:
  for i,(a,ev,stat) in enumerate(pool.map(poolitem,paths)):
   stats.append(stat);c[stat['status']]+=1
   for path,s in ev:print(s,'',path,file=ck)
   for d,t in a:
    if d['native']:seq[d['sha']]=t
    if wr is None:wr=csv.DictWriter(f,list(d),lineterminator='\n');wr.writeheader()
    wr.writerow(d)
   if i%2000==0:print(i,c)
 save(D/'pool_scope.csv',stats); dump(R/'sequences.json',seq)
 print(c,len(seq))
