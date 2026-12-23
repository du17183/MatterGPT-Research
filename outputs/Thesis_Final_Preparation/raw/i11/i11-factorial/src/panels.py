from pathlib import Path
import sys,json
B=Path(__file__).resolve().parents[1];E=B.parent
sys.path[:0]=[str(E/'innovation2-cross-wave1/src'),str(E/'innovation2-graph-edit-wave41/src')]
import seal_live as s
from build_dataset import historic_exposure
s.ROOT=B;s.RNG=764150823
s.BLOCKS=tuple(a+'-'+b for a,m in [('formal','abcdef')] for b in m)
old=s.exclusions
ex=set().union(*(v for k,v in historic_exposure().items() if B.name not in k))
for f in E.glob('innovation2-*-wave4[567]/config/candidate-order.json'):
 for group in s.read(f).values():
  ex.update(s.key(row['raw']) for row in group if isinstance(row,dict) and 'raw' in row)
for k in s.read(next(E.glob('*wave46/config/prior.json'))):ex.add(tuple(map(tuple,k)))
s.exclusions=lambda vocab: old(vocab)|ex
s.main()
p=B/'config/live-seal.json';data=s.read(p)
for i,r in enumerate(data['rosters'].values()):
 r.update(checkpoint=9301,seeds=[s.RNG+31029+917*i,s.RNG+51203+917*i]);r.pop('seed')
data.update(extra_exclusions=len(ex))
p.write_text(json.dumps(data,indent=2)+'\n')
import hashlib,random
# Keep exactly the first 48 as selected by the original sampler. Never replace.
pool={n:[] for n in s.SPLIT}
def length(a):
 return sum(bool(s.key(token)) for token in a['raw'].split())
for name in s.BLOCKS:
 rows=s.read(B/f'config/roster-{name}.json')
 for row in rows:pool[len(s.key(row['raw']))].append(row)
(B/'raw/draw-order.json').write_text(json.dumps(pool,indent=1))
for n,q in pool.items():q.sort(key=length)
for ix,name in enumerate(s.BLOCKS):
 out=[];level=ix//2
 for n,c in s.SPLIT.items():
  out+=pool[n][level*2*c+ix%2:(level+1)*2*c:2]
 random.Random(s.RNG+ix).shuffle(out)
 p=B/f'config/roster-{name}.json'
 p.write_text(json.dumps(out,indent=2)+'\n')
 a=data['rosters'][name];a.update(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),atoms=[length(x) for x in out],load=['low','mid','high'][level])
 print(name,a['atoms'],sum(a['atoms']),a['seeds'])
(B/'config/live-seal.json').write_text(json.dumps(data,indent=2)+'\n')
