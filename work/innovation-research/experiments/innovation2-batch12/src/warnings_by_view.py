"""Diagnose non-fatal native log messages without changing its acceptance."""
from recheck import B,g,ProcessPoolExecutor
from collections import Counter
from contextlib import redirect_stdout,redirect_stderr
import sys,json,logging,io,math
def det(a,b,c):
 return sum(a[i]*(b[(i+1)%3]*c[(i+2)%3]-b[(i+2)%3]*c[(i+1)%3]) for i in range(3))
def certify(w):
 k=next(i for i,v in enumerate(w) if v in g.indices)
 n=sum(a in g.elements for a in w[:k]);edges=[[] for _ in range(n)]
 for i in range(k,len(w),3):
  a,b,t=w[i:i+3];a,b=int(a),int(b)
  v=tuple('-o+'.index(c)-1 for c in t)
  edges[a].append((b,v)); edges[b].append((a,tuple(-x for x in v)))
 origin={};cycles=set();components=0
 for h in range(n):
  if h in origin:continue
  origin[h]=(0,0,0);stack=[h];components+=1
  while stack:
   a=stack.pop()
   for b,t in edges[a]:
    v=tuple(x+y for x,y in zip(origin[a],t))
    if b not in origin:origin[b]=v;stack.append(b)
    else:
     d=tuple(x-y for x,y in zip(v,origin[b]))
     if any(d):cycles.add(min(d,tuple(-x for x in d)))
 base=[];index=0
 for a in sorted(cycles):
  if not base:base.append(a)
  elif len(base)==1 and any(a[i]*base[0][j]!=a[j]*base[0][i] for i,j in [(0,1),(0,2),(1,2)]):base.append(a)
  elif len(base)==2 and det(*base,a):base.append(a);break
 if len(base)==3:
  from itertools import combinations
  for t in combinations(sorted(cycles),3):
   index=math.gcd(index,abs(det(*t)))
   if index==1:break
 return [components,len(base),index]
def check(line):
 r=json.loads(line);out=[];tests=[]
 for ids in r['views']:
  text=' '.join(g.itos[i] for i in ids[1:-1])
  tests.append(certify(text.split()))
  buffer=io.StringIO()
  logging.basicConfig(stream=buffer,force=True,level=logging.ERROR)
  with redirect_stdout(buffer),redirect_stderr(buffer):
   ok=g.native(text)
  assert ok
  s=buffer.getvalue().lower()
  out.append([int('obtain the lattice basis' in s),int('independent cocycle basis' in s),int(bool(s))])
 assert tests[0]==tests[1]==tests[2]
 return [r['group'],tests[0],out]
if __name__=='__main__':
 counts=Counter();dist=Counter()
 with (B/'raw/numerical_flags.jsonl').open('w') as f, ProcessPoolExecutor(10) as pool,(B/'data/views.jsonl').open() as source:
  for j,(group,x,flags) in enumerate(pool.map(check,source,chunksize=16)):
   print(json.dumps([group,x,flags]),file=f)
   dist[str(x)]+=1
   counts['flagged_groups']+=int(any(a[2] for a in flags))
   counts['view_discordance']+=int(len(set(map(tuple,flags)))>1)
   for a in flags:counts.update(dict(lattice=a[0],cocycle=a[1],any=a[2]))
   if j%5000==4999:print(j+1,counts,flush=True)
 d=dict(warnings=counts,components_rank_index=dist)
 (B/'raw/numerical_flags.json').write_text(json.dumps(d,indent=2))
 print(d)
