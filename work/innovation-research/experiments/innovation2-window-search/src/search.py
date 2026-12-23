"""One-step value of information for irreversible whole-pool matching."""
from assign import *
import math
from functools import lru_cache
policies=['update','order','edge','binary','ordinal']
@lru_cache(None)
def perm(n):
 return np.array(list(itertools.permutations(range(n))))
def val(a):
 # packed matching, shape ... x n x n
 n=a.shape[-1]
 if n==0:return np.zeros(a.shape[:-2])
 if n==1:return a[...,0,0]
 z=perm(n)
 return a[...,np.arange(n),z].sum(-1).max(-1)
def topval(s):return np.partition(s,3,axis=-1)[...,3:].sum(-1)
def objective(x,w):
 marginal=np.einsum('e,eijk->ijk',w,x[...,1])
 idx,v=top3(marginal)
 return idx,v,assignment(v)
def obsprob(x,binary):
 return np.stack([x[...,0]+x[...,2],x[...,1]],axis=-1)if binary else x
def products(a):
 # a is E x selected triples x 3 items x K classes
 return (a[:,:,0,:,None,None]*a[:,:,1,None,:,None]*a[:,:,2,None,None,:]).reshape(*a.shape[:2],-1)
def rollout_at_edge(x,w,i,j,T,binary):
 n=x.shape[1];hit=x[...,1]
 instant=(w@hit[:,i,j,:])[T].sum(1)
 if n==1:return instant,instant
 unnorm=products(obsprob(x[:,i,j,T,:],binary))*w[:,None,None]
 assert np.allclose(unnorm.sum(axis=(0,2)),1)
 z=np.delete(np.delete(hit,i,axis=1),j,axis=2)
 # Expected optimal recourse via positive homogeneity. No division by low-probability observations.
 weighted=(unnorm.reshape(len(w),-1).T@z.reshape(len(w),-1)).reshape(-1,n-1,n-1,6)
 future=val(topval(weighted)).reshape(len(T),-1).sum(1)
 return instant,instant+future
def limits(x,w):
 hv=topval(x[...,1])
 return float(val(topval(np.einsum('e,eijk->ijk',w,x[...,1])))),float(w@val(hv))
def choose(x,w,mode):
 idx,v,a=objective(x,w);n=len(a)
 lower,upper=limits(x,w)
 best=None
 if mode=='update' or n==1:
  i=int(v[np.arange(n),a].argmax());j=a[i]
  return i,j,idx[i,j],lower,lower,upper
 for i in range(n):
  for j in ([a[i]] if mode=='order'else range(n)):
   T=idx[i,j][None,:] if mode in ['order','edge'] else tri
   ins,q=rollout_at_edge(x,w,i,j,T,mode=='binary')
   k=np.lexsort((np.arange(len(T)),-np.round(ins,12),-np.round(q,12)))[0]
   key=(round(q[k],12),round(ins[k],12))
   if best is None or key>best[0]:best=(key,i,j,T[k],q[k])
 _,i,j,T,opt=best
 assert lower-1e-9<=opt<=upper+1e-9,(lower,opt,upper)
 return i,j,T,lower,opt,upper
class Desk:
 """The only query interface used during a block. All three picks are irreversible."""
 def __init__(self,y):self.__y=y;self.log=[]
 def commit(self,i,j,t):
  assert len(set(t))==len(t)==3 and min(t)>=0 and max(t)<6
  assert all(i!=r[0]and j!=r[1] for r in self.log)
  self.log.append((int(i),int(j),tuple(map(int,t))))
  return cls(self.__y[i,t],centers[j])
def run(x,desk,mode,b):
 w=np.full(len(x),1./len(x));p=list(range(6));z=list(range(6));trace=[]
 for step in range(6):
  i,j,T,base,info,ev=choose(x,w,mode)
  pi,tj=p.pop(i),z.pop(j)
  y=desk.commit(pi,tj,T)
  binary=mode=='binary';o=(y==1).astype(int) if binary else y
  lik=obsprob(x[:,i,j,:,:],binary)[:,T,o].prod(-1)
  assert lik.min()>0
  h=int((y==1).sum())
  trace.append(dict(block=b,mode=mode,step=step,pool=pi,target=centers[tj],ids=','.join(map(str,T)),feedback=','.join(map(str,o)),hits=h,static=round(base,9),recourse=round(info,9),perfect_expert=round(ev,9),pre_rf=round(w[0],9),pre_et=round(w[1],9),pre_hgb=round(w[2],9)))
  w=w*lik;w/=w.sum()
  x=np.delete(np.delete(x,i,axis=1),j,axis=2)
 assert len(desk.log)==6
 return trace
def synthetic():
 rng=np.random.default_rng(342);p=rng.random((3,3,3,6,3));p/=p.sum(axis=-1,keepdims=True);w=np.array([.1,.4,.5])
 for m in [False,True]:
  for q in range(3):
   e=rng.integers(0,3);f=rng.integers(0,3);t=tri[int(rng.integers(0,len(tri)))]
   ins,pred=rollout_at_edge(p,w,e,f,t[None,:],m)
   z=np.delete(np.delete(p,e,axis=1),f,axis=2)
   value=0
   for y in itertools.product(range(2 if m else 3),repeat=3):
    h=w*obsprob(p[:,e,f],m)[:,t,list(y)].prod(-1)
    prob=h.sum();idx,v,a=objective(z,h/prob)
    value+=prob*(v[np.arange(len(a)),a].sum()+y.count(1))
   assert abs(value-pred[0])<1e-10
 for m in policies:
  i,j,t,q0,q1,u=choose(np.repeat(p[:1],3,axis=0),w,m);assert abs(q1-q0)<1e-10 and abs(q1-u)<1e-10
 print('Synthetic joint/conditional posterior and identical-expert checks passed')
def execute(split):
 D=dict(np.load(R/(split+'_matrix.npz')))
 Y=labels(split).reshape(-1,6,6)
 mat=np.stack([D[k]for k in ['RF','ET','HGB']],axis=1)
 assert np.allclose(mat.mean(1),D['mix'],rtol=1e-10,atol=1e-11)
 trace=[]
 for b,x in enumerate(mat):
  for mode in policies:trace+=run(x,Desk(Y[b]),mode,b)
  if b%6==5:print('finished',split,b+1,flush=True)
 emit(R/(split+'_events.csv'),trace)
if __name__=='__main__':
 synthetic()
 for name in sys.argv[1:]:
  if name=='confirm':check('lock.sha256')
  execute(name)
