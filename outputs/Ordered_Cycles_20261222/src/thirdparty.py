# Numerical/semantic checks only, no C++/Python speed ratio.
from common import *
import inspect,networkx as nx
from types import SimpleNamespace
from networkx.algorithms.cycles import _bounded_cycle_search as networkx_root
f=Path('external/bsdfs.py')
official=hashlib.sha256(f.read_bytes()).hexdigest()
assert official=='23fb0d23b081ccde5036040b62619d1067eb71a957511810946d7b588c8d24fc'
sys.path.insert(0,str(f.parent.absolute()))
from bsdfs import bsdfs
meta=dict(nx=nx.__version__,nxhash=hashlib.sha256(inspect.getsource(networkx_root).encode()).hexdigest(),author_hash=official)
G={1:[4,5],2:[4,5],3:[1,2],4:[1,2],5:[3]}
def wrap(s):
 p={i:[] for i in s}
 for i,ts in s.items():
  for j in ts:p[j].append(i)
 return SimpleNamespace(succ=s,pred=p)
# Unadapted paper witness, no degree filter or dedup here.
meta['k5_gs_witness']={'bs':list(bsdfs(wrap(G),1,1,5)),'networkx':[p+[1] for p in networkx_root(G,[1],5)]}
Path('results/external.json').write_text(json.dumps(meta,indent=1))
print(meta)
def evaluate(t,uid,gold):
 n=len(t);g=wrap({v+1:row[:row[65]].tolist() if row[65]!=1 else [] for v,row in enumerate(t)})
 for arm in ['author','networkx']:
  y=np.zeros_like(gold)
  for r in g.succ:
   neighbors=g.succ[r]
   if n<=2 or t[r-1,64]==1:continue
   f=next((i for i,w in enumerate(neighbors) if w!=1),None)
   if f is None:continue
   g.succ[r]=[neighbors[f]]+neighbors[:f]+neighbors[f+1:]
   gen=(bsdfs(g,r,r,6) if arm=='author' else (p+[r] for p in networkx_root(g.succ,[r],6)))
   seen=set();paid=0
   for p in gen:
    l=len(p)-1
    if l<3:continue
    paid+=1;k=tuple(sorted(p[1:]));m=len(seen)
    if k not in seen:
     y[r-1,m*10:m*10+l]=p[1:]
     y[r-1,200+m]=l;seen.add(k)
    if paid==500 or len(seen)==20:break
   y[r-1,219]=min(19,len(seen))
   g.succ[r]=neighbors
  bad=np.any(y!=gold,axis=1)
  if bad.any():
   tag=Path('raw/third_'+arm+'.npz')
   if not tag.exists():np.savez(tag,uid=uid,t=t,y=y,gold=gold)
  yield dict(id=uid,arm=arm,roots=n,bad=int(bad.sum()),bad_fields=int((y!=gold).sum()),hash=hashlib.sha256(y.tobytes()).hexdigest())
with open('raw/official.csv','w') as out:
 for k,row in enumerate(panels()):
  if row['family'] not in ['GFN','NCI1','COIL-DEL','DD']:continue
  t=matrix(row);a=np.empty((len(t),220),np.int32)
  execute(t,(500,20),4,a)
  for d in evaluate(t,row['id'],a):write(out,d)
  if k%20==0:print(k,flush=True);out.flush()
 for i,t in enumerate([table([[2]*5+[3],[3]*5,[1]*5+[4],[1,2],[],[]]),table([[3,2,2],[3,1],[1,2]])]):
  for d in evaluate(t,'duplicate'+str(i),reference(t,[(500,20)])[500,20]):write(out,d)
print('completed')

