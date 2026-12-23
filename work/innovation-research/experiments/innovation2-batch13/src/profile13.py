"""CPU replay using archived operators. No masks or decoder changes."""
from base13 import *
from time import process_time_ns
import base13,platform,random,networkx as nx
from sympy.matrices.normalforms import hermite_normal_form
from itertools import combinations
from math import gcd
from networkx.utils import UnionFind
sys.path[:0]=[str(next((E.parent/'archive/early').glob('*p10/src'))),str(E/'innovation2-graph-edit-wave41/src')]
from voltage_graph import ZERO,add,sub,neg,independent
from periodic import c2,structure
for x in 'ZERO add sub neg independent hermite_normal_form combinations gcd'.split():setattr(base13,x,globals()[x])
loadsrc('P160_*/src/systems166.py','Forest')
from functools import lru_cache
base13.lru_cache=lru_cache
loadsrc('P174_*/src/gain179.py','subgroup')
from base13 import Forest,subgroup
def bench(kind,x):
 n,e,w,s=x
 if kind=='c2':return c2(s)
 if kind=='rank_final':return structure(w)[1:]
 if kind=='snf_final':return exact(n,e)[1]
 if kind=='rank_recompute':
  for i in range(len(e)):res=structure(w[:len(w)-3*(len(e)-i-1)])[1:]
  return res
 if kind=='bfs_final':
  a=nx.Graph();a.add_nodes_from(range(n));a.add_edges_from((u,v) for u,v,*_ in e)
  return nx.number_connected_components(a)
 if kind=='uf':
  d=UnionFind(range(n));k=n
  for u,v,*_ in e:
   if d[u]!=d[v]:d.union(u,v);k-=1
  return k
 f=Forest(n)
 if kind=='weighted':
  for u,v,*t in e:f.insert((u,v,tuple(t)))
  return f.components,len(f.basis)
 h=();di=();first=0
 for i,(u,v,*t) in enumerate(e):
  t=tuple(t)
  if len(h)<3 or di!=(1,1,1):
   a,p=f.find(u);b,z=f.find(v)
   if a==b:
    gap=add(t,sub(p,z))
    if any(gap):h,di=(subgroup if kind=='hnf_cached' else subgroup.__wrapped__)((*h,gap))
  f.insert((u,v,t))
  need=f.components-1+3-di.count(1)
  left=415-(len(w)-3*(len(e)-i-1))
  if not first and left<3*need+1:first=i+1
 return f.components,di,first
if __name__=='__main__':
 mask=os.sched_getaffinity(0);core=min(mask);os.sched_setaffinity(0,{core})
 keys=[z['sha'] for z in rows(R/'ledger.csv') if z['cohort']=='Q01' and z['receipt']=='1']
 ss=read(R/'sequences.json');gg={z['sha']:z for z in rows(D/'graphs.csv')}
 def prep(h):
  s=ss[h];a,e=unpack(s);return len(a),e,s.split(),s
 panel=[prep(h) for h in keys];cnt=sum(len(w)+1 for _,_,w,_ in panel);edges=sum(len(e) for _,e,*_ in panel)
 metrics=['c2','bfs_final','uf','weighted','rank_final','rank_recompute','snf_final','hnf_prefix','hnf_cached']
 diag=[];cost=[]
 for h,r in gg.items():
  if r['kind']=='unit' and h not in keys:continue
  x=prep(h);k,di,j=bench('hnf_prefix',x)
  assert k==int(r['components']) and list(di)==json.loads(r['pooled']) and bool(j)==bool(int(r['impossible']))
  if j:diag.append(dict(sha=h,first_impossible_edge=j,m=len(x[1]),remaining_observed_edges=len(x[1])-j,remaining_tokens_before_EOS=3*(len(x[1])-j)))
  if h in keys:
   assert bench('c2',x) and bench('rank_final',x)==bench('weighted',x)==bench('rank_recompute',x)==(k,len(di))
   assert bench('uf',x)==bench('bfs_final',x)==k
 save(D/'prefix_deadlines.csv',diag)
 print(len(panel),cnt,edges,len(diag),Counter(x['remaining_observed_edges'] for x in diag))
 for m in metrics:
  for x in panel[:16]:bench(m,x)
 for rnd in range(7):
  order=metrics.copy();random.Random(1300+rnd).shuffle(order)
  for k,m in enumerate(order):
   t=process_time_ns()
   for x in panel:bench(m,x)
   ns=process_time_ns()-t
   cost.append(dict(round=rnd,position=k,metric=m,cpu_ns=ns,calls=len(panel),tokens=cnt,edges=edges,us_token=ns/1000/cnt,us_seq=ns/1000/len(panel)))
 save(D/'cpu.csv',cost)
 for m in metrics:print(m,np.median([x['us_token'] for x in cost if x['metric']==m]))
 dump(R/'machine.json',dict(platform=platform.platform(),python=sys.version,core=core,model=next(x for x in Path('/proc/cpuinfo').read_text().splitlines() if 'model name' in x),numpy=np.__version__,nx=nx.__version__,sympy=__import__('sympy').__version__))
