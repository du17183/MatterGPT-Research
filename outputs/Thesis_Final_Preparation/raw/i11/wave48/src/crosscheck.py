"""Separate stdlib check against persisted D4 decisions. No dependencies on the audit functions."""
from pathlib import Path
import json,hashlib,math
B=Path(__file__).resolve().parents[1]
read=lambda p:json.loads(p.read_bytes())
A=B/'raw'
p=read(B/'config/protocol.json')
blocks=read(A/'blocks.json')
assert len(blocks)==18 and read(A/'differences.json')==[]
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
   assert len(q)==3 and all(h['target_id']==z['structure_group'] and h['sampling_seed']==read(B/'config/live-seal.json')['rosters'][v['block']]['seeds'][0]+j for h in q)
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
assert (panels,total,proposals)==(90,2340,4212)
print('confirmed',panels,total,proposals)
(A/'independent_check.json').write_text(json.dumps(records,indent=1))
assert all(i['last_delivery']<j['cold_start'] for i,j in zip(records,records[1:]))
assert len({r['cold_start'] for r in records})==90
print('independent clocks and outputs checked')
