"""Independent stdlib check from raw launches and per-pool receipts. No W49 stats imports."""
import csv,hashlib,json,math,collections
from pathlib import Path
B=Path(__file__).resolve().parents[1];A=B/'raw'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def write(n,rows):
 with (A/n).open('w') as f:
  c=csv.DictWriter(f,fieldnames=list(rows[0]));c.writeheader();c.writerows(rows)
plan=read(B/'config/protocol.json')
roster=read(B/'config/live-seal.json')['rosters']
locks=read(A/'blocks.json')
assert read(A/'differences.json')==[]
fields=('target_id','condition','seed','sampling_seed','reconstruction_seed','tape_sha','slices','status','native_parse','forward','tokens')
def trace(v):return [[s[a] for a in fields] for s in v]
runs=[];refs={};atoms=[];stages=[];last=None;targets=[]
for v in plan['order']:
 b=v['block'];k=v['k'];r=roster[b]
 cfg=B/f'config/roster-{b}.json';assert sha(cfg)==r['sha256'];ro=read(cfg)
 assert len(ro)==r['count']
 for n in v['order']:
  p=A/f'live-{b}-{k}-{n}';g=p.with_name(p.name+'-generate')
  stamp=read(p/'runtime.json');metadata=read(g/'results.json')
  start=stamp['start'];assert (stamp['arm'],stamp['pool_count'],stamp['workers'])==('b3',r['count'],6)
  gap=None if last is None else start-last
  assert last is None or gap>0
  last=stamp['end'];ident=f'{b}:{k}'
  z=locks[ident][n]
  assert 'RTX 4090' in metadata['device']
  assert read(p/'resident_workers/dag-plan.json')=={'static':True,'shared':True}
  rg=p/'resident_workers/shared';q=read(rg/'ready.json');assert q['threads']==1
  procs=q['workers'];d4=read(rg/'shared-d4.json');assert d4['pid']==procs['d4']
  assert set(procs)=={'d4','0','2','4','6','8','10'}
  p_on,c_on=plan['factors'][n]
  for l,lane in [('geom',rg),('p0',p/'p0-resident/worker-1'),('alignn',p/'alignn-resident/worker-1')]:
   dl=read(lane/'deferred.json');counts=collections.Counter(e[0] for e in dl['trace']);assert dl['mode']==n
   if l=='p0':
    assert dl['engine']==('freeze' if p_on else 'optimize_for_inference')
   if l!='geom':assert int(read(lane/'launch.json')['core'])==(12 if l=='p0' else 14)
   tags=[e[2] for e in dl['trace'] if e[0] in ('plot','call')]
   expected_caps=(l!='alignn' and c_on==1)
   assert bool(counts['cap'])==expected_caps
   if l=='alignn':assert ('sklearn.metrics' in tags)==(not c_on)
   stages.append(dict(panel=b,k=k,arm=n,stage=l,engine=dl.get('engine'),model=dl.get('model_sha'),elapsed=dl['elapsed'],compile_s=dl.get('compile_s'),caps=counts['cap'],symbol=counts['call'],plot=counts['plot'],forced=counts['force'],plt=dl.get('plt'),sklearn=dl.get('sklearn'),trace_digest=pack(dl['trace'])))
  count=collections.Counter();end=[];run_slots=[];panels=[]
  for i,j in enumerate(ro):
   folder=p/f'pool_{i:03d}'
   queue=read(folder/'queue.json');ledger=read(g/f'proposal-ledger/{i:03d}.json')
   offers=ledger['proposals']
   assert len(offers)==6 and len(queue)==len(ledger['selected'])==3
   assert all(h['sampling_seed']==r['seeds'][k]+i and h['seed']==9301 and h['target_id']==j['structure_group'] for h in offers+queue)
   count['proposals']+=6;count['slots']+=3
   start_at=metadata['measurements'][i]['end']
   posted=read(folder/'evaluation/work/endpoint_records.json');assert len(posted)==3
   slotends=[]
   for w in range(3):
    sub=folder/f'draw-{w:03d}';rr=read(folder/f'draw-{w:03d}.runtime.json')
    assert rr['returncode']==0 and start<=rr['end']
    slotends.append(rr['end']);run_slots.append(rr['end'])
    g0=posted[w]['geometry'];count['valid_geometry']+=int(g0['valid'])
    if (sub/'receipt.json').exists():
     assert rr['worker_pid']==procs[str(rr['cpu_core'])]
     rec=read(sub/'receipt.json');assert rec['arm']=='b3';count['b3']+=1
     for h in rec.get('stages',[]):
      count['physical']+=h.get('physical_scalar_evaluations') or 0
     count['traces']+=int(any(h.get('trace_sha') for h in rec.get('stages',[])))
    else:
     assert rr['outcome']=='GENERATION_FILTER'
    ff=sub/'p96/structures/0000.cif'
    if ff.is_file():count['cif_files']+=1
   ev=read(folder/'evaluation_runtime.json');pools=[]
   if ev['status']=='DELIVERED':
    assert ev['d4']['worker_pid']==d4['pid'] and ev['d4']['returncode']==0
    d=read(folder/'pipeline_result.json')['pools'][0]
    assert d['unique_reasonable']==d['selected_unique']<=3
    count['valid']+=d['reasonable_cifs'];count['unique']+=d['selected_unique']
    rows=read(folder/'pools.json')[0]
    pools=[d['selected_ids'],rows['distance'],[[r0.get(a) for a in ('valid','id','cif_sha','geom_sha','P0','gap','eform','e3','joint')] for r0 in rows['rows']]]
    count['gap']+=sum(bool(u['valid'] and u['gap_hit']) for u in rows['rows'])
    count['eform']+=sum(bool(u['valid'] and u['eform_hit']) for u in rows['rows'])
    count['joint']+=len({u['e3'] for u in rows['rows'] if u['valid'] and u['joint']})
    end.append(d['delivered']);assert d['delivered']>=max(max(slotends),d4['end'],ev['p0']['end'],ev['alignn']['end'])
   else:assert ev['status']=='NO_RECONSTRUCTED_CIF' and not any(a['geometry']['valid'] for a in posted)
   fingerprint=pack([trace(offers),ledger['selected'],trace(queue),pools])
   assert refs.setdefault((b,i),fingerprint)==fingerprint
   panels.append(fingerprint)
   targets.append(dict(block=b,k=k,arm=n,index=i,case=j['structure_group'],seed=r['seeds'][k]+i,fingerprint=fingerprint,generated=start_at-start,last_slot=max(slotends)-start,delivered=d['delivered']-start if pools else None))
  T=max(end)-start
  assert 0<T and max(end)<=stamp['end'] and T==z['seconds'] and abs(z['rate']-60*count['unique']/T)<1e-10
  assert all(count[f]==z[f] for f in ('valid','unique','gap','eform','joint','proposals'))
  assert max(run_slots)-start==z['last_b3']
  runs.append(dict(block=b,k=k,arm=n,position=v['order'].index(n)+1,N=len(ro),runtime_start=start,last_D4=max(end),shell_end_excluded=stamp['end'],gap_since_prior=gap,T=T,R=60*count['unique']/T,fingerprint=pack(panels),**{f:count[f] for f in ['slots','proposals','b3','valid_geometry','valid','unique','eform','gap','joint','physical','traces','cif_files']}))
assert len(runs)==96 and len(refs)==144 and len(targets)==1152
assert sum(r['proposals'] for r in runs)==6912 and sum(r['slots'] for r in runs)==3456
assert len({t['model'] for t in stages if t['stage']=='p0'})==1
write('independent.csv',runs);write('independent_targets.csv',targets);write('stage_traces.csv',stages)
print('verified 96 independent clocks, 144 distinct targets across 1152 cases, 6912 proposals, 3456 slots')
print('max inter-run gap',max((r['gap_since_prior'] or 0,r['block'],r['k'],r['arm']) for r in runs))
for n in plan['arms']:
 print(n,{k:sum(t[k] for t in runs if t['arm']==n) for k in ['valid','unique','b3','traces','physical','cif_files']})
