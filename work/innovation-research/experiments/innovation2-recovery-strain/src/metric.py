"""Blind metric estimate. No reference targets in model inputs."""
from bank import *
LO=.88**2;HI=1.12**2;ETA=.5;I=np.eye(3)
class Profiles:
 def __init__(self):
  a=np.load(A/'shells.npz')
  self.idx=a['idx'];self.logr=np.log(a['d']);self.x=self.logr-self.logr.mean(1,keepdims=True)
  codes=(a['z'].astype(int)[:,None]*128+a['p']).ravel()
  self.order=np.argsort(codes,kind='stable');self.code=codes[self.order]
 def propose(self,z,u,f,rank):
  k=z*128+u
  a,b=np.searchsorted(self.code,[k,k+1]);ind=self.order[a:b]
  if len(ind)<4:return None
  ii,jj=np.divmod(ind,K)
  dist=np.sum((self.x[ii]-f)**2,axis=1)+4*(self.x[ii,jj]-f[rank])**2
  seen=set();bag=[]
  for h in np.argsort(dist,kind='stable'):
   src=self.idx[ii[h]]
   if src in seen:continue
   seen.add(src);bag.append(self.logr[ii[h],jj[h]])
   if len(seen)==16:break
  if len(bag)<4:return None
  med=np.median(bag);mad=1.4826*np.median(abs(np.array(bag)-med))
  return float(med),float(max(.025,mad)),len(bag)
def evidence(s,bank):
 z=np.array(s.atomic_numbers,dtype=int)
 lengths,pairs,edges,cloud=neighborhoods(s.lattice.matrix,s.frac_coords,z,protect=True)
 data=[];shells=[]
 for j,x in enumerate(lengths):
  f=np.log(x[:K]);f-=f.mean()
  items=[]
  for l in range(K):
   prop=bank.propose(z[j],int(pairs[j,l]),f,l)
   if prop is not None:
    med,mad,n=prop;v=edges[j,l]/x[l]
    items.append(dict(site=j,other=int(pairs[j,l]),rank=l+1,observed=float(x[l]),logd=med,scatter=mad,count=n,v=v.tolist(),weight=1/mad**2))
  norm=sum(t['weight']for t in items)
  for t in items:t['weight']/=norm
  data.extend(items)
  gap=np.diff(np.log(x));a=int(np.argmax(gap))
  if gap[a]>=math.log(1.02):
   # All omitted points are provably too far to overtake any protected inner point.
   w=cloud[j];r=np.linalg.norm(w,axis=1)
   assert np.allclose(r[:9],x)
   far=w[a+1:][r[a+1:]<=x[a]*math.sqrt((HI-ETA)/(LO-ETA))+1.e-7]
   if len(far):shells.append((w[:a+1],far))
 return data,shells
def fit(data,robust=True):
 if not data:return I.copy()
 vec=np.array([t['v']for t in data]);Q=vec[:,:,None]*vec[:,None,:]
 y=np.array([(math.exp(t['logd'])/t['observed'])**2 for t in data])
 w=np.array([t['weight']for t in data]);w/=sum(w)
 M=I.copy()
 for it in range(400):
  err=np.einsum('ijk,jk->i',Q,M)-y
  if robust:err=err/np.sqrt(1+(err/.08)**2)
  grad=np.einsum('i,ijk->jk',w*err,Q)+.04*(M-I)
  e,V=np.linalg.eigh(M-grad/1.04)
  N=(V*np.clip(e,LO,HI))@V.T
  if np.max(abs(N-M))<1.e-10:return N
  M=N
 return M
def constraints(shells,one=False):
 pairs=[]
 for inner,outer in shells:
  if one:inner,outer=inner[-1:],outer[:1]
  q=lambda v:v[:,:,None]*v[:,None,:]
  pairs.append((q(outer)[:,None]-q(inner)[None,:]).reshape(-1,3,3))
 return np.concatenate(pairs)if pairs else np.empty((0,3,3))
def protect(M,G):
 c=np.trace(M)/3
 d0=(c-ETA)*np.trace(G,axis1=1,axis2=2)
 slope=np.einsum('ijk,jk->i',G,M-c*I)
 assert min(d0,default=1)>0
 mask=slope<0
 alpha=min(1.,float(np.min(-d0[mask]/slope[mask],initial=1.)))
 out=c*I+alpha*(M-c*I)
 assert np.all(np.einsum('ijk,jk->i',G,out-ETA*I)>-1.e-7)
 if alpha<1-1e-7:assert np.min(d0+(alpha+1.e-7)*slope)<0
 return out,alpha
def apply(s,M):
 a,U=np.linalg.eigh(M);F=(U*np.sqrt(a))@U.T
 return Structure(s.lattice.matrix@F,s.species,s.frac_coords)
def methods(s,bank,constant):
 d,sh=evidence(s,bank);g=constraints(sh);ls=fit(d,False);h=fit(d)
 md=snap(math.exp(np.median([t['logd']-math.log(t['observed']) for t in d]))) if d else 1.
 q,st=dls(s)
 z={'B3':(I,1.),'DLS':(q*q*I,1.),'fixed':(constant**2*I,1.),'median':(md**2*I,1.),
    'LS':(ls,1.),'H':(h,1.),'LS_guard':protect(ls,g),'H_boundary':protect(h,constraints(sh,True)),'M_full':protect(h,g)}
 outputs={}
 for arm,(M,alpha) in z.items():
  eig=np.linalg.eigvalsh(M)
  if arm!='DLS':assert eig.min()>=LO-1.e-8 and eig.max()<=HI+1.e-8
  v=apply(s,M) if not np.array_equal(M,I) else s.copy()
  ok=valid(v)
  if not ok:v=s.copy()
  diff=np.einsum('ijk,jk->i',g,M if ok else I)
  count=int((diff<-1.e-7).sum())
  lost=int((diff-ETA*np.trace(g,axis1=1,axis2=2)<-1.e-7).sum())
  if arm in ['M_full','LS_guard']:assert not (count or lost)
  outputs[arm]=dict(M=M.tolist(),output=(M if ok else I).tolist(),alpha=alpha,raw_valid=ok,backoff=1-ok,
   valid=valid(v),invert=count,margin_fail=lost,shortest=float(np.sqrt(eig.min())),longest=float(np.sqrt(eig.max())))
 return dict(sites=len(s),sites_informed=len(set(t['site'] for t in d)),edges=len(d),shells=len(sh),constraints=len(g),dls_status=st,evidence=d,arms=outputs)
