"""Cross-check historical live seed manifests and reduced composition keys against sealed test arms."""
from metrics import *
sys.path.insert(0,str(E/'innovation2-wave8/src'))
from rosters import key
history=set();documented=set();manifests=[]
for f in sorted(E.glob('*/config/live-seal.json')):
 if f.parent.parent==B:continue
 m=read(f)
 if not isinstance(m.get('rosters'),dict):continue
 before=len(history)
 for v in m['rosters'].values():
  if not isinstance(v,dict):continue
  seeds=[v.get('seed')]+list(v.get('seeds',[]))
  for seed in seeds:
   if isinstance(seed,int):history.update(range(seed,seed+8))
 if len(history)>before:manifests.append(str(f.relative_to(E)))
for f in E.glob('*/config/roster-*.json'):
 if f.parent.parent==B:continue
 rows=read(f)
 if isinstance(rows,list):
  documented.update(key(r['raw']) for r in rows if isinstance(r,dict) and isinstance(r.get('raw'),str))
keys=set();tapes=set();records=[]
for s,v in rosters().items():
 for j,a in enumerate(read(B/f'config/roster-{s}.json')):
  c=key(a['raw']);assert c and c not in keys
  keys.add(c)
  used=[z+j for z in v['seeds'][:(1 if s.startswith('formal') else 2)]]
  tapes.update(used)
  records.append(dict(block=s,pool=j,id=a['structure_group'],formula=''.join(k+str(n) for k,n in c),phase=a['phase'],energy=a['property'],reference_gap=a['gap'],tapes='|'.join(map(str,used))))
with (A/'roster.csv').open('w') as h:
 w=csv.DictWriter(h,fieldnames=records[0]);w.writeheader();w.writerows(records)
stats=dict(n=len(keys),tapes=len(tapes),compositions_against=len(documented),composition_overlap=len(keys&documented),history_seeds=len(history),tape_overlap=len(tapes&history),manifests=manifests)
print({k:v for k,v in stats.items() if k!='manifests'})
save(A/'independence.json',stats)
