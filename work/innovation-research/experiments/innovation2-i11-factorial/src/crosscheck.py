"""Separate stdlib check against persisted D4 decisions. No dependencies on the audit functions."""
from pathlib import Path
import json,hashlib,math
B=Path(__file__).resolve().parents[1]
read=lambda p:json.loads(p.read_bytes())
A=B/'raw'
p=read(B/'config/protocol.json')
blocks=read(A/'blocks.json')
assert len(blocks)==15 and read(A/'differences.json')==[]
total=0;proposals=0;panels=0;records=[]
for v in p['order']:
 key=v['block']+':'+str(v['k'])
 for n in v['order']:
  d=A/('live-'+key.replace(':','-')+'-'+n);run=read(d/'runtime.json')
  g=d.with_name(d.name+'-generate')
  assert read(g/'results.json')['device'].endswith('RTX 4090')
  targets=read(B/'config'/('roster-'+v['block']+'.json'))
  ends=[];count=0;valid=0
  for j,z in enumerate(targets):
   pool=d/f'pool_{j:03d}'
   q=read(pool/'queue.json')
   assert len(q)==3 and all(h['target_id']==z['structure_group'] and h['sampling_seed']==v['seed']+j for h in q)
   h=q if n=='fixed' else read(g/f'proposal-ledger/{j:03d}.json')['proposals']
   assert len(h)==p['candidates'][n]
   proposals+=len(h);total+=len(q)
   if (pool/'pipeline_result.json').exists():
    a=read(pool/'pipeline_result.json')['pools'][0]
    ends.append(a['delivered']);valid+=a['reasonable_cifs'];count+=a['selected_unique']
   else:assert read(pool/'evaluation_runtime.json')['status']=='NO_RECONSTRUCTED_CIF'
  t=max(ends)-run['start']
  ref=blocks[key][n]
  assert count==ref['unique'] and valid==ref['valid'] and t==ref['seconds'] and abs(count*60/t-ref['rate'])<1e-9
  records.append(dict(key=key,arm=n,cold_start=run['start'],last_delivery=max(ends),seconds=t,reasonable=valid,delivered=count,rate=count*60/t))
  panels+=1
assert (panels,total,proposals)==(132,3168,5976)
print('confirmed',panels,total,proposals)
(A/'independent_check.json').write_text(json.dumps(records,indent=1))
assert all(i['last_delivery']<j['cold_start'] for i,j in zip(records,records[1:]))
assert len({r['cold_start'] for r in records})==132
for v in p['order']:
 if v['kind']!='repeat':continue
 for n in v['order']:
  original='live-'+v['block']+'-0-'+n
  twin=original.replace('-0-'+n,'-2-'+n)
  assert read(A/original/'runtime.json')['start']!=read(A/twin/'runtime.json')['start']
  for j in range(8):
   for f in ([f'pool_{j:03d}.json'] if n=='fixed' else [f'proposal-ledger/{j:03d}.json']):
    ds=[read(A/(k+'-generate')/f) for k in (original,twin)]
    val='requests' if n=='fixed' else 'proposals'
    for a,b in zip(ds[0][val],ds[1][val],strict=True):
     for key in ('target_id','sampling_seed','tape_sha','slices','condition','tokens'):
      assert a[key]==b[key]
print('all run clocks disjoint, identical repeat generation tapes')
