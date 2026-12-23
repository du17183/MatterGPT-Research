"""Independent parser check; pre-load the native grammar before forking workers."""
import sys,json,hashlib
from collections import Counter
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
B=Path(__file__).resolve().parents[1];E=B.parent
sys.path.insert(0,str(E/'innovation2-wave8/src'))
from grammar_snapshot import original
g,stamps=original(E.parent,B.parents[3]/'slices-inverse-generation')
sys.path.insert(0,str(E.parent/'archive/project/experiments/P30_constrained_curriculum/src'))
from mask30 import Masks,Prefix
mask=Masks(g)
def verify(line):
 r=json.loads(line);base=None;token=0;ok=[];duplicates=0
 assert len(set(tuple(v) for v in r['views']))==3
 for j,ids in enumerate(r['views']):
  assert ids[0]==g.stoi['>'] and ids[-1]==g.stoi['<'] and len(ids)<=416
  p=Prefix(g)
  for i,k in enumerate(ids[1:]):
   assert k in mask.allowed_ids(p,415-i)
   p.append(g.itos[k]);token+=1
  assert p.phase=='ended'
  w=[g.itos[k] for k in ids[1:-1]]
  pos=next(i for i,a in enumerate(w) if a in g.indices)
  h=[a for a in w[:pos] if a in g.elements]
  assert len(h)==r['nodes'] and pos+2==r['prompt'] and w[pos]=='0'
  perm=r['witness'][j-1]['old_to_new'] if j else list(range(len(h)))
  assert sorted(perm)==list(range(len(h))) and [h[u] for u in perm]==h
  edges=Counter()
  for i in range(pos,len(w),3):
   a,b=[perm.index(int(k)) for k in w[i:i+2]];x=w[i+2];assert len(x)==3 and x in g.labels
   y=''.join(dict(zip('o+-','o-+'))[c] for c in x)
   edges[min((a,b,x),(b,a,y))]+=1
  if not j:base=edges;duplicates=sum(n-1 for n in edges.values())
  assert base==edges and ids[:pos+2]==r['views'][0][:pos+2]
  ok.append(g.native(' '.join(w)))
 return r['group'],ok,token,duplicates
if __name__=='__main__':
 with ProcessPoolExecutor(10) as w,(B/'data/views.jsonl').open() as source,(B/'raw/native_replay.jsonl').open('w') as f:
  a=Counter()
  for group,ok,tok,n in w.map(verify,source,chunksize=16):
   print(json.dumps([group,ok,tok,n]),file=f)
   a.update(dict(groups=1,passed=sum(ok),failed=3-sum(ok),tokens=tok,duplicate_triples=n))
 print(a);(B/'raw/recheck.json').write_text(json.dumps(dict(checks=a,stamps=stamps),indent=2))
 assert a['passed']==60000 and not a['failed']
