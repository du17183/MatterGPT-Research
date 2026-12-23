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
def freeze():
 cfg=load(C/'plan.json');u={}
 for r in sorted(read(A/'roster.csv'),key=lambda r:H('ws-rep-v1/'+r['id'])):
  if int(r['old']): continue
  u.setdefault(r['system'],r)
 rows=sorted(u.values(),key=lambda r:H('ws-split-v1/'+r['system']))
 bank=[r for r in rows if int(r['lib'])]
 fresh=[r for r in rows if not int(r['lib'])]
 assert len(fresh)==1376 and len(bank)==968
 emit(A/'unused.csv',fresh[1368:]);emit(A/'reference.csv',bank)
 for split,q in [('dev',fresh[:432]),('test',fresh[432:1368])]:
  panel=[]
  for k,f in enumerate(group(q)):
   for ii,r in enumerate(f):
    panel.append(dict(pool=k,slot=ii,target=cfg['centers_eV'][k%6],**r))
  emit(A/(split+'.csv'),panel)
  print(split,len(panel),len(panel)//6)
 assert len({r['system']for r in rows})==len(rows)
 for name in ['reference','dev','test']:
  r=read(A/(name+'.csv'));X=np.stack([feature(row)[1]for row in r])
  np.save(A/(name+'.npy'),X)
 print('bank',len(bank),'features',X.shape[1])
def reveal(part):
 assert part in ('reference','dev','test')
 if part=='test':
  assert load(R/'dev_ceiling.json')['release']
  check('pretest.sha256')
 members={r['id']for r in read(A/(part+'.csv'))}
 v=[dict(id=r['jid'],mbj=r['mbj_bandgap'])for r in source() if r['jid'] in members]
 assert len(v)==len(members)
 emit(A/(part+'_labels.csv'),v)
 print(part,'labels',len(v))
def check(name):
 for line in (C/name).read_text().splitlines():
  h,p=line.split(maxsplit=1);assert sha((B/p).read_bytes())==h,p
if __name__=='__main__':
 for k in sys.argv[1:]:
  if k=='freeze':freeze()
  else:reveal(k)
