"""Exact test on persisted binary64 inputs. No use of solved q or structures for the screen."""
import pandas as pd,numpy as np,math,hashlib,itertools,time
from fractions import Fraction as F
from pathlib import Path
def certificate(H,C,b):
 n=len(b);f=C.shape[1];assert np.isin(C,[0,1]).all() and (C.sum(1)==1).all()
 labels=C.argmax(1)
 # One common binary denominator ensures exact sums even across different
 # orders. Each numpy float is promoted exactly to Python binary64.
 D=1
 for x in (H,b):
  nz=x[x!=0]
  if len(nz):
   _,e=np.frexp(nz);D=max(D,1<<max(0,53-int(e.min())))
 def exact(x):
  a,c=float(x).as_integer_ratio();assert D%c==0
  return a*(D//c)
 entries=[]
 for r in range(f):
  idx=np.where(labels==r)[0];k=len(idx);assert k
  v=[exact(b[i]) for i in idx];tot=sum(v)
  # Only within-fragment entries enter diag(PHP)
  row=[sum(map(exact,H[i,idx])) for i in idx];gross=sum(row)
  for j,i in enumerate(idx):
   entries.append((k,F(k*v[j]-tot,k*D),F(k*k*exact(H[i,i])-2*k*row[j]+gross,k*k*D)))
 norm=sum(abs(u)+abs(v) for k,u,v in entries) or F(1)
 return tuple(sorted((k,u/norm,v/norm) for k,u,v in entries))
def tests():
 H=np.diag([4.,6.,4.,5.]);C=np.array([[1,0],[1,0],[0,1],[0,1]]);b=np.array([2.,5.,1.,3.])
 Y=np.arange(8).reshape(4,2);s=np.array([2.,-1.])
 J=4*H+Y@C.T+C@Y.T;d=4*b+C@s
 p=[3,1,0,2];c=C[p,::-1];a=J[p,:][:,p]
 base=certificate(H,C,b)
 assert base==certificate(a,c,d[p]) and base!=certificate(H,C,b+[0,1,0,0])
 def solve(a,c,b):return np.linalg.solve(np.block([[a,c],[c.T,np.zeros((2,2))]]),np.r_[b,0,0])[:4]
 assert np.max(abs(solve(H,C,b)[p]-solve(a,c,d[p])))<1e-13
 # Off-diagonals can change while leaving centered diagonals and rhs unchanged.
 C=np.ones((4,1));B=np.array([[0,1,-1,0],[1,0,0,-1],[-1,0,0,1],[0,-1,1,0]])
 assert certificate(H,C,b)==certificate(H+B,C,b)
 P=np.eye(4)-np.ones((4,4))/4
 assert np.max(abs(P@B@P))>0
tests()
s=pd.read_csv('results/systems.csv').query("panel=='gen'").merge(pd.read_csv('results/capture_gen.csv').query('step==1')[['id','nbf','a','b']],on='id')
start=time.perf_counter();certs={};out=[]
for r in s.itertuples():
 with np.load('data/systems/gen_'+r.id+'.npz') as z:
  n=r.n;A=z['a'];b=z['b'];assert (b[n:]==0).all()
  certs[r.id]=certificate(A[:n,:n],A[:n,n:],b[:n])
for (db,comp),g in s.groupby(['db','comp']):
 for x,y in itertools.combinations(g.itertuples(),2):
  same=(x.a==y.a and x.b==y.b)
  passes=(x.n==y.n and x.frag==y.frag and certs[x.id]==certs[y.id])
  out.append(dict(db=db,comp=comp,left=x.id,right=y.id,same_n=x.n==y.n,same_shape=x.n==y.n and x.frag==y.frag,same_nbf=x.nbf==y.nbf,same_kkt=same,possible=passes,increment=passes and not same))
q=pd.DataFrame(out);print(len(q),'pairs',q.iloc[:,4:].sum().to_dict(),'seconds',time.perf_counter()-start)
q.to_csv('results/quotient_pairs.csv',index=False)
print(q.query('increment').head(8))
print('observed non-identical NBF count',s.nbf.nunique(),len(s))

