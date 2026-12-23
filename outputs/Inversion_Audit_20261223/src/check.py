import sys,json,math,os,gzip,csv,hashlib,warnings
from pathlib import Path
import numpy as np,pandas as pd
from graph import parse,base,projected
from inputs import label,sha
from pymatgen.io.cif import CifParser
import spglib
warnings.filterwarnings('ignore')
def consistency(mode):
 rng=np.random.default_rng(92906)
 ids=pd.read_csv('data/'+mode+'.csv').set_index('uid')
 m=pd.read_csv('data/'+mode+'_base.csv').set_index('uid')
 assert set(m.index)==set(ids.index)
 data=[json.loads(x) for x in gzip.open('raw/'+mode+'.jsonl.gz','rt')]
 assert set(r['uid'] for r in data)==set(ids.index)
 subset=set(rng.choice(ids.index,100,replace=False))
 audit=[]
 for r in data:
  uid=r['uid'];s=ids.loc[uid]
  assert sha(r['cif'].encode())==s['cif']==r['cif_sha256'] and sha(r['slices'].encode())==r['input_sha256'] and sha(s.body.encode())==uid
  if uid not in subset:continue
  a,e=parse(s.body);y=label(r['cif'],a)
  assert y==[s.y,s.ys]
  st=CifParser.from_str(r['cif'],frac_tolerance=0).parse_structures(primitive=False)[0]
  q=spglib.get_symmetry((st.lattice.matrix,st.frac_coords,st.atomic_numbers),symprec=.01)
  rest=int(not (q['rotations']==-np.eye(3)).all((1,2)).any())
  audit.append(dict(uid=uid,label=y[0],recheck=rest))
 df=pd.DataFrame(audit);df.to_csv('results/'+mode+'_cif_checks.csv',index=False)
 print('label check',mode,len(df),sum(df.label!=df.recheck),flush=True)
 test=[]
 for uid in [*m.query('inv==1').index[:120],*m.query('inv==0').index[:100]]:
  a,e=parse(ids.loc[uid].body);o,state=base(a,e);v=projected(state)
  n=len(a);ix=rng.permutation(n);b=a[np.argsort(ix)];q=e.copy();q[:,:2]=ix[e[:,:2]]
  t=rng.integers(-3,4,(n,3));g=np.array([[1,1,-1],[0,1,0],[0,0,-1]])
  q[:,2:]=e[:,2:]@g+t[q[:,0]]-t[q[:,1]]
  mask=rng.random(len(q))<.5;q[mask,:2]=q[mask,1::-1];q[mask,2:]*=-1;rng.shuffle(q)
  f,alt=base(b,q);w=projected(alt)
  err=max(abs(v[k]-w[k]) for k in v)
  assert o['ops']==f['ops'] and o['collision']==f['collision'] and err<1e-6,(uid,err)
  F,ops,D,B,x=state
  h=1.e-5;delta=rng.normal(size=len(e))
  def shift(y):
   weight=np.ones(len(e))+y*delta
   return -np.linalg.pinv(D.T@(weight[:,None]*D))@D.T@(weight[:,None]*B)
  slope=np.max(abs((shift(h)-shift(-h))/(2*h)-F@delta))
  assert slope<1.e-5,(uid,slope)
  test.append(dict(uid=uid,ops=len(ops),err=err,slope=slope))
 u=pd.DataFrame(test);u.to_csv('results/'+mode+'_invariance.csv',index=False)
 print('invariance,gradient',mode,len(u),u.err.max(),u.slope.max())
for mode in sys.argv[1:]:consistency(mode)

