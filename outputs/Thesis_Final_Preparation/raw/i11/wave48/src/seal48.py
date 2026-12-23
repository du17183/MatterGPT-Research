from pathlib import Path
import sys,json
B=Path(__file__).resolve().parents[1];E=B.parent
sys.path[:0]=[str(E/'innovation2-cross-wave1/src'),str(E/'innovation2-graph-edit-wave41/src')]
import seal_live as s
from build_dataset import historic_exposure
s.ROOT=B;s.RNG=813129271
s.BLOCKS=tuple(a+'-'+b for a,m in [('base','abcdef')] for b in m)
old=s.exclusions
ex=set().union(*(v for k,v in historic_exposure().items() if B.name not in k))
for f in E.glob('innovation2-*-wave4[567]/config/candidate-order.json'):
 for group in s.read(f).values():
  ex.update(s.key(row['raw']) for row in group if isinstance(row,dict) and 'raw' in row)
for k in s.read(next(E.glob('*wave46/config/prior.json'))):ex.add(tuple(map(tuple,k)))
s.exclusions=lambda vocab: old(vocab)|ex
s.main()
import hashlib,random
config=B/'config'
manifest=s.read(config/'live-seal.json')
names=list(s.BLOCKS)
index={}
new=set()
for ix,panel in enumerate('abc'):
 out=[]
 for g in names[2*ix:2*ix+2]:
  by={i:[] for i in s.SPLIT}
  for row in s.read(config/f'roster-{g}.json'):
   k=s.key(row['raw']);assert k not in new and k not in ex
   new.add(k);by[len(k)].append(row)
  for j in [0,1]:
   chunk=[by[2][j],*by[3][2*j:2*j+2],by[4][j]]
   random.Random(s.RNG+100*ix+len(out)).shuffle(chunk)
   out.extend(chunk)
 for cond,count,w,cp in [('ref',8,6,9301),('small',4,6,9301),('large',16,6,9301),('cpu3',8,3,9301),('ck2',8,6,9302),('ck3',8,6,9303)]:
  bl=panel+'-'+cond;rows=out[:count];payload=json.dumps(rows,indent=2)+'\n'
  (config/f'roster-{bl}.json').write_text(payload)
  index[bl]=dict(panel=panel,profile=cond,count=count,workers=w,sha256=hashlib.sha256(payload.encode()).hexdigest(),checkpoint=cp,seeds=[s.RNG+30311+2001*ix],atoms=sum(sum(bool(s.key(t)) for t in r['raw'].split()) for r in rows))
assert len(new)==48
prior=set()
for p in E.glob('*/config/live-seal.json'):
 if p.parent.parent==B:continue
 for z in s.read(p).get('rosters',{}).values():
  if not isinstance(z,dict):continue
  for a in [z.get('seed'),*z.get('seeds',[])]:
   if isinstance(a,int):prior.update(range(a,a+int(z.get('count',8))))
seeds=set(i for z in index.values() for i in range(z['seeds'][0],z['seeds'][0]+z['count']))
assert len(seeds)==48 and not seeds&prior
manifest.update(assignment=manifest['rosters'],rosters=index,extra_exclusions=len(ex),seeds_excluded=len(prior),new_compositions=len(new))
(config/'live-seal.json').write_text(json.dumps(manifest,indent=2)+'\n')
print([(k,z['count'],z['atoms'],z['seeds']) for k,z in index.items()]);print('history',len(ex),len(prior))
