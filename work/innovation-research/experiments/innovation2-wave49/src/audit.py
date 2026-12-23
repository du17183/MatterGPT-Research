"""Replay all arithmetic from unmodified endpoint receipts. No model, no fitting."""
from metrics import *
import collections, itertools
P=read(B/'config/protocol.json');names=P['arms']
def write(file,arr):
 if arr:
  keys=list(dict.fromkeys(k for r in arr for k in r))
  with (A/file).open('w') as f:
   z=csv.DictWriter(f,fieldnames=keys);z.writeheader();z.writerows(arr)
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
def details(bl,k,n):
 p=root(bl,k,n);g=p.with_name(p.name+'-generate');start=read(p/'runtime.json')['start']
 rg=p/'resident_workers/shared';geo=read(rg/'deferred.json')
 costs=dict(geom_s=geo['elapsed'],geo_plt=geo['plt'],ready=read(rg/'ready.json')['ready']-start)
 for l in ['p0','alignn']:
   j=read(p/f'{l}-resident/worker-1/deferred.json')
   costs.update({l+'_s':j['elapsed'],l+'_plt':j['plt'],l+'_sk':j['sklearn']})
 d4=bits(n)[0]
 if d4:sel=read(rg/'shared-d4.json')
 else:
  warm=list(p.glob('selector_resident/bootstrap-*/warm.json'))
  assert len(warm)==1,warm
  sel=read(warm[0])
 costs.update(d4_setup=sel['end']-sel['start'],d4_ready=sel['end']-start,d4_begin=sel['start']-start)
 for stage in ['p0','alignn']:
  logs=[json.loads(line) for f in sorted(p.glob(f'pool_*/evaluation/work/{stage}/predictions.jsonl')) for line in f.read_text().splitlines() if line.strip()]
  costs[stage+'_records']=len(logs)
  costs[stage+'_service']=sum(x['wall_s'] for x in logs)
  costs[stage+'_hash']=digest([{a:x.get(a) for a in ('cif_sha256','structure_sha256','weight_sha','identity','P0','gap','eform')} for x in logs])
 axes=['p0','alignn','d4'];evaluations=[read(t) for t in sorted(p.glob('pool_*/evaluation_runtime.json'))]
 for l in axes:
  events=[v[l] for v in evaluations if l in v and v[l] and 'end' in v[l]]
  if events:costs.update({l+'_first':min(z['end'] for z in events)-start,l+'_last':max(z['end'] for z in events)-start})
 assert not read(p/'startup_schedule.json')['errors']
 slots=[];sigs=[];matches=[]
 for i in range(rosters()[bl]['count']):
  pool=p/f'pool_{i:03d}';v=read(pool/'queue.json')
  b=root(bl,k,'S0')/pool.name
  old=read(b/'queue.json')
  if n!='fixed':
   assert ref.compact_trace(v)==ref.compact_trace(old)
   t=read(g/f'proposal-ledger/{i:03d}.json');q=read(b.parent.with_name(b.parent.name+'-generate')/f'proposal-ledger/{i:03d}.json')
   assert t['selected']==q['selected'] and ref.compact_trace(t['proposals'])==ref.compact_trace(q['proposals'])
  else:
   q=read(b.parent.with_name(b.parent.name+'-generate')/f'proposal-ledger/{i:03d}.json')
   assert ref.compact_trace(v)==ref.compact_trace(q['proposals'][:3])
  records=read(pool/'evaluation/work/endpoint_records.json')
  pr=read(pool/'pools.json')[0] if (pool/'pools.json').exists() else {}
  for j,h in enumerate(v):
   folder=pool/f'draw-{j:03d}'
   rr=read(pool/f'draw-{j:03d}.runtime.json')
   reached=(folder/'receipt.json').exists()
   if reached:
    rec=read(folder/'receipt.json')
    assert rec['arm']=='b3'
   else:
    assert rr['outcome']=='GENERATION_FILTER' and not rr['log'],(folder,rr)
    rec=dict(status=rr['outcome'])
   obj=rec.get('result',{});geometry=records[j]['geometry'];stages=rec.get('stages',[])
   sig=[{w:d.get(w) for w in ('trace_sha','point_trace_sha','grad_trace_sha','objectives_sha','x_end_sha','final_parameters_sha256','physical_scalar_evaluations','physical_budget')} for d in stages]
   row=dict(block=bl,k=k,arm=n,pool=i,slot=j,reached_b3=reached,case=h['target_id'],proposal=h.get('proposal_request_id',''),valid=geometry['valid'],end_state=obj.get('status',rec.get('status')),outcome=rr['outcome'],seconds=rr['end']-rr['start'],end=rr['end']-start,worker_rss_kib=rr.get('worker_max_rss_kib'),stages=len(sig),recorded_traces=sum(bool(z['trace_sha']) for z in sig),physical=sum(z['physical_scalar_evaluations'] or 0 for z in sig),solver_digest=digest(sig),cif=obj.get('cif_sha256'),endpoint_cif=geometry.get('cif_sha256'),endpoint_structure=geometry.get('structure_sha256'),graph=obj.get('graph_cert_sha256'),input=rec.get('input_sha256'),panel_sha=digest(canonical(pool)))
   if (folder/'p96/structures/0000.cif').exists():
    row['file_sha']=hashlib.sha256((folder/'p96/structures/0000.cif').read_bytes()).hexdigest()
   phase=obj.get('diagnostics',{}).get('phase_seconds',{})
   row.update(inner=phase.get('get_inner_p_target'),solver=phase.get('lbfgsb'),relax=phase.get('relax'))
   slots.append(row)
   sig_fields=('input','graph','solver_digest','valid','end_state','outcome','cif','file_sha','endpoint_cif','endpoint_structure','panel_sha')
   sig_row={k:row.get(k) for k in sig_fields}
   sigs.append(sig_row)
  matches.append([i,digest(canonical(pool)),digest(pr.get('distance'))])
 assert len(slots)==3*rosters()[bl]['count']
 actual=read(rg/'ready.json')['workers']
 assert set(actual)==set(map(str,P['cores'][str(rosters()[bl]['workers'])][:rosters()[bl]['workers']]))|({'d4'} if d4 else set()),actual
 if d4:
  plan=read(rg.parent/'dag-plan.json')
  assert plan==dict(shared=True,static=True)
  pred=read(p/'p0-resident/worker-1/deferred.json')
  costs.update(compile_s=pred['compile_s'],engine=pred['engine'],model_sha=pred['model_sha'])
 heaviest=max(slots,key=lambda v:v['end'])
 costs['residual_after_b3']=max(z['end'] for z in [ref.score(p/f'pool_{i:03d}') for i in range(rosters()[bl]['count'])] if z['end'] is not None)-start-heaviest['end']
 costs['svc_inner']=sum(z['inner'] or 0 for z in slots)
 costs['svc_relax']=sum(z['relax'] or 0 for z in slots)
 costs.update(last_b3=heaviest['end'],last_job=heaviest['case'],longest_b3=max(v['seconds'] for v in slots),rss_max_mib=max((v['worker_rss_kib'] or 0) for v in slots)/1024,guard_count=sum(len(t.read_text().splitlines()) for t in rg.glob('guard-*.jsonl')),signature=digest(sigs))
 m=read(g/'results.json')['measurements']
 costs['first_gpu_ready']=min(a['end'] for a in m)-start
 costs['last_gpu_ready']=max(a['end'] for a in m)-start
 return costs,slots,sigs
def check(v):
 bl,k=v['block'],v['k']
 locked=read(A/f'checked-{bl}-{k}.json')['table']
 groups={};data=[];slots=[];mismatch=[];truth=None
 for n in ['S0']+[a for a in v['order'] if a!='S0']:
  items,t=arm(bl,k,n)
  assert t==locked[n]
  stats,s,p=details(bl,k,n)
  t.update(stats)
  t.update(position=v['order'].index(n)+1,**rosters()[bl])
  if n=='S0':truth=p
  if n!='fixed':
   for j,(u,w) in enumerate(zip(truth,p,strict=True)):
    if u!=w:mismatch.append(dict(block=bl,k=k,arm=n,j=j,fields=[q for q in u if u[q]!=w[q]]))
   if n!='S0':
    for field in ['p0_hash','alignn_hash']:
     if t[field]!=groups['S0'][field]:mismatch.append(dict(block=bl,k=k,arm=n,fields=[field]))
  groups[n]=t;data.extend(items);slots.extend(s)
 return dict(arms=groups,targets=data,slots=slots,mismatch=mismatch)
def main():
 table={};timings=[];targets=[];slots=[];bad=[]
 for v in P['order']:
  bl,k=v['block'],v['k'];key=bl+':'+str(k)
  if not (A/f'checked-{bl}-{k}.json').exists():continue
  cached=A/f'audit-{bl}-{k}.json'
  if '--full' in sys.argv or not cached.exists():save(cached,check(v))
  report=read(cached)
  table[key]=g=report['arms']
  timings.extend(dict(block=bl,k=k,arm=n,**t) for n,t in g.items())
  targets.extend(report['targets']);slots.extend(report['slots']);bad.extend(report['mismatch'])
  if k==1:
   for n,t in g.items():
    for q in ['signature','p0_hash','alignn_hash','unique','valid','joint','native','tok','gap','eform']:
     if t[q]!=table[bl+':0'][n][q]:bad.append(dict(block=bl,k=k,arm=n,fields=['repeat-'+q]))
 save(A/'blocks.json',table);save(A/'differences.json',bad)
 write('timing.csv',timings);write('per_target.csv',targets);write('slots.csv',slots)
 print('checked',len(table),'mismatches',len(bad),bad[:2])
 if table:
  z=next(reversed(table));print(z,[(n,round(t['seconds'],3),t['unique']) for n,t in table[z].items()])
if __name__=='__main__':main()
