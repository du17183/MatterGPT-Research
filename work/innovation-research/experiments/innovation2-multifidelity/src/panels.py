from roster import *
import numpy as np,ast,warnings
from pymatgen.core import Element
def feature(r):
 d=dict(ast.literal_eval(r['formula']));s=sum(d.values());v=np.zeros(118);g=np.zeros(18);w=np.array([n/s for n in d.values()]);elements=[Element(a) for a in d];prop=[]
 for e,a in zip(elements,w):
  v[e.Z-1]=a;g[e.group-1]+=a
  with warnings.catch_warnings():
   warnings.simplefilter('ignore')
   xi=e.X if math.isfinite(e.X)else 0.
  prop.append([e.Z,e.row,e.group,xi,float(e.atomic_mass),float(e.atomic_radius or 0),int(e.is_metal)])
 p=np.array(prop);top=np.zeros(118)
 top[elements[p[:,3].argmax()].Z-1]=1.
 # L2 geometry for grouping is independent of the labels.
 def l2(x):return x/np.linalg.norm(x)
 z=np.r_[l2(v),l2(g),top]
 x=np.r_[[float(r[k]) for k in ['opt','energy','density','atom','spg']],len(w),-w@np.log(w),w@p,p.min(0),p.max(0),p.max(0)-p.min(0),np.sqrt(w@((p-w@p)**2)),g,v]
 assert np.isfinite(x).all()
 return z,x
def group(rows):
 n=len(rows);Z=np.stack([feature(r)[0]for r in rows])
 done=np.zeros(n,bool);groups=[]
 for k in range(n):
  if done[k]:continue
  d=np.sum((Z-Z[k])**2,axis=1);d[done]=np.inf;d[k]=-1
  ids=np.argsort(d,kind='stable')[:6]
  assert len(ids)==6 and not done[ids].any()
  done[ids]=True;groups.append((H('ws-order-v1/'+rows[k]['id']),sorted([rows[i] for i in ids],key=lambda t:H('ws-cand-v1/'+t['id']))))
 assert done.all()
 return [g for k,g in sorted(groups)]
def check(name):
 for line in (C/name).read_text().splitlines():
  h,p=line.split(maxsplit=1);assert sha((B/p).read_bytes())==h,p
