"""A shared atom at zero plus two alternative positive empirical CDFs; bounds do not train a mixer."""
from old import *
from data import oldsets
from scipy.sparse import csr_matrix
spec=load(C/'design.json')
def inp(n,eps=True):
 x=np.load(A/f'{n}.npy');rows=read(A/f'{n}.csv');e=read(A/f'{n}_eps.csv')
 assert [r['id']for r in rows]==[r['id']for r in e]
 assert x.shape==(len(rows),178) and np.allclose(x[:,0],[float(r['opt'])for r in rows])
 if not eps:return x
 z=[]
 for r in e:
  a=[r[k]for k in ['epsx','epsy','epsz']]
  if not all(a):z.append([0.,0.,0.,0.,1.]);continue
  v=np.sort(np.array(a,float));v=np.sign(v)*np.log1p(abs(v))
  z.append([*v,v[-1]-v[0],0.])
 z=np.c_[x,z];assert np.isfinite(z).all()
 return z
def opts(s,leaf=3):return dict(n_estimators=256,min_samples_leaf=leaf,max_features=.5,n_jobs=1,random_state=s)
def forest(F,X,y,Z):
 F.fit(X,y)
 tr=F.apply(X);te=F.apply(Z)
 def encoded(leaves):
  n,m=leaves.shape
  return csr_matrix((np.ones(n*m),((np.arange(n)[:,None]+np.zeros(m,int)).ravel(),(leaves+offset).ravel())),shape=(n,offset[-1]+width[-1]))
 width=tr.max(0)+1;offset=np.cumsum(width)-width
 U=encoded(tr);V=encoded(te)
 weights=(V@U.T.multiply((1/np.maximum(np.array(U.sum(0)).ravel(),1))[:,None])).toarray()/tr.shape[1]
 assert np.allclose(weights.sum(1),1) and weights.min()>=0
 if isinstance(F,ExtraTreesRegressor): assert np.allclose(weights@y,F.predict(Z),atol=1e-9)
 return weights
def pair(X,y,Z,s):
 assert y.min()>=0
 ok=y>0
 p=(ExtraTreesClassifier(**opts(s)).fit(X,ok).predict_proba(Z)[:,1]+RandomForestClassifier(**opts(s)).fit(X,ok).predict_proba(Z)[:,1])/2
 v=y[ok];u=X[ok,0]
 w=forest(ExtraTreesRegressor(**opts(s)),X[ok],np.c_[v,v-u],Z)
 W=np.c_[1-p,w*p[:,None]]
 T0=np.broadcast_to(np.r_[0.,v],W.shape)
 T1=np.c_[np.zeros(len(p)),np.maximum(v.min(),(v-u)[None,:]+Z[:,0,None])]
 assert (T1[:,1:]>0).all() and np.allclose(W.sum(1),1.)
 return T0,T1,W
def median(T,W):
 idx=np.argsort(T,axis=1,kind='stable')
 i=(np.take_along_axis(W,idx,axis=1).cumsum(1)>=.5).argmax(1)
 return T[np.arange(len(i)),idx[np.arange(len(i)),i]]
def event(T,W):
 return np.stack([(W*(np.abs(T-t)<=width)).sum(1)for t in centers],axis=1)
def action(p):
 z=reorder({'p':p})['p'];ix,m=top3(z)
 j=np.array([assignment(b)for b in m]);q=np.arange(len(j))[:,None];i=np.arange(6)
 assert np.allclose(m[q,i,j].sum(1),m[:,i,perms].sum(-1).max(1))
 return j,ix[q,i,j]
def score(y,j,r):
 u=y.reshape(-1,6,6)
 assert (np.sort(j,axis=1)==np.arange(6)).all() and (np.diff(np.sort(r,axis=-1),axis=-1)>0).all()
 return (abs(np.take_along_axis(u,r,axis=2)-centers[j,None])<=width).sum(2)
def terms(T0,T1,W,y):
 # Exact integral on all distinct jump intervals, ties give width zero.
 n=len(y);z=np.zeros((n,1));i=np.arange(n)[:,None]
 grid=np.c_[T0,T1,y];order=np.argsort(grid,axis=1)
 dt=np.diff(grid[i,order],axis=1)
 D=np.c_[-W,W,z][i,order].cumsum(1)[:,:-1]
 E0=np.c_[W,np.zeros_like(W),z-1][i,order].cumsum(1)[:,:-1]
 a,b,c=[(dt*v).sum(1)for v in [D*D,-D*E0,E0*E0]]
 return a,b,c
