from collections import Counter
import numpy as np
from pymatgen.core import Element
import warnings
from functools import lru_cache
warnings.filterwarnings("ignore")
@lru_cache(None)
def element(z):
 a=Element(z)
 return [float(a.Z),float(a.group or 0),float(a.row),float(a.X) if np.isfinite(float(a.X)) else 0.,float(a.atomic_radius or 1.5)]
def parse(body):
 v=body.split();k=next(i for i,t in enumerate(v) if t.isdecimal())
 edges=np.array([[int(v[j]),int(v[j+1])]+['-o+'.index(w)-1 for w in v[j+2]] for j in range(k,len(v),3)],int)
 return np.array(v[:k]),edges
def orient(i,j,t):
 return min((int(i),int(j),*map(int,t)),(int(j),int(i),*map(int,-t)))
def inversion(a,e,x):
 # connected harmonic embedding. An inversion can only pair vertices whose
 # sums are equal modulo lattice translations. Verify every edge exactly.
 k=[(v,*np.rint(1e7*y).astype(int).__mod__(10000000)) for v,y in zip(a,x)]
 if len(set(k))!=len(x):return [],1
 freq=Counter(a);root=min(range(len(a)),key=lambda i:(freq[a[i]],a[i]))
 edges=Counter(orient(i,j,t) for (i,j),t in zip(e[:,:2],e[:,2:]))
 ops=[]
 for j in np.flatnonzero(a==a[root]):
  w=x[root]+x[j]-x[:,None,:]-x[None,:,:]
  ok=(abs(w-np.rint(w)).max(2)<1.e-7)&(a[:,None]==a[None,:])
  if (ok.sum(1)>1).any():return [],1
  if not ok.any(1).all():continue
  p=ok.argmax(1)
  if not np.array_equal(p[p],np.arange(len(p))):continue
  h=np.rint(w[np.arange(len(p)),p]).astype(int)
  check=Counter(orient(p[u],p[v],h[v]-h[u]-t) for (u,v),t in zip(e[:,:2],e[:,2:]))
  if check==edges:ops.append(p)
 return ops,0
def summarize(out,k,v):
 x=np.array(v,float).reshape(-1)
 if x.size==0:x=np.zeros(1)
 for name,r in zip(['lo','avg','std','hi'],[x.min(),x.mean(),x.std(),x.max()]):out[k+'_'+name]=r
def power(out,k,a):
 # a maps edge perturbations into observable coordinates
 val=np.linalg.eigvalsh(a@a.T)
 val=val[val>1e-9]
 if len(val)==0:val=np.zeros(1)
 out.update({k+'_rank':int((val>0).sum()),k+'_op':val.max(),k+'_eff':val.sum()**2/(1.e-12+val@val),k+'_frob':val.sum(),k+'_low':val.min()})
 summarize(out,k+'_edge',np.sum(a*a,axis=0))
def base(a,e):
 n=len(a);m=len(e);u,v=e[:,:2].T;t=e[:,2:]
 D=np.eye(n)[v]-np.eye(n)[u];L=D.T@D
 lam,U=np.linalg.eigh(L);pinv=(U[:,lam>1.e-8]/lam[lam>1.e-8])@U[:,lam>1.e-8].T
 x=-pinv@D.T@t
 H=t+D@x
 w,V=np.linalg.eigh(H.T@H/m)
 # normalize the unknown lattice by whitening the three harmonic columns
 B=(H@V)/np.sqrt(np.where(w>1e-10,w,1.));B[:,w<=1e-10]=0
 rank=sum(w>1e-10);connected=sum(lam<1.e-8)==1
 ops,collision=inversion(a,e,x) if connected and rank==3 else ([],2)
 attr=np.array([element(k) for k in a])
 freq=Counter(a);deg=np.bincount(e[:,:2].flatten(),minlength=n)
 mult=list(Counter(tuple(sorted((i,j))) for i,j in e[:,:2]).values())
 o=dict(n=n,m=m,nspecies=len(freq),ratio=m/n,loops=int(sum(u==v)),hom=float(np.mean(a[u]==a[v])),multi=sum(h>1 for h in mult),distinctpairs=len(mult),odd=sum(q%2 for q in freq.values()))
 summarize(o,'deg',deg);summarize(o,'mult',mult);summarize(o,'stoich',list(freq.values()))
 for j in range(attr.shape[1]):
  summarize(o,'attr'+str(j),attr[:,j]);summarize(o,'bond'+str(j),abs(attr[u,j]-attr[v,j]))
 # Vertex color count and ambiguity with edge multiplicity
 C=a.tolist();adj=[[] for _ in C]
 for i,j in e[:,:2]:adj[i].append(j);adj[j].append(i)
 for j in range(3):
  labels=[(c,tuple(sorted(C[k] for k in adj[i]))) for i,c in enumerate(C)]
  lab={z:i for i,z in enumerate(sorted(set(labels)))};C=[lab[c] for c in labels]
  o['wl'+str(j)]=len(lab)
 o.update(inv=len(ops)>0,ops=len(ops),collision=collision,rank=rank,components=int(sum(lam<1e-8)))
 summarize(o,'fixed',[sum(p==np.arange(n)) for p in ops])
 summarize(o,'lap',lam[lam>1.e-8]);summarize(o,'resistance',np.einsum('ij,ji->i',D,pinv@D.T))
 norm=np.linalg.norm(B,axis=1)
 summarize(o,'harmonic',norm)
 summarize(o,'strain',norm/(attr[u,4]+attr[v,4]))
 rigidity=(D[:,:,None]*B[:,None,:]).reshape(m,-1)
 s=np.linalg.svd(rigidity,compute_uv=False);pos=s[s>1e-8]
 summarize(o,'rigid',pos);o['nullity']=3*n-len(pos)-3
 F=-(pinv@D.T)[:,None,:]*B.T[None,:,:]
 power(o,'ordinary',F.reshape(3*n,-1))
 return o,(F,ops,D,B,x)
def projected(state):
 F,ops,D,B,x=state;n,h,m=F.shape
 out={};stats=[];signals=[]
 for p in ops:
  A=(F+F[p])/2;A=A-A.mean(0)
  A=A.reshape(n*h,m)
  d={};power(d,'loss',A)
  d['mass']=np.sum(A*A)/(np.sum(F*F)+1.e-12)
  d['concentration']=np.max(np.sum(A*A,axis=0))/(np.sum(A*A)+1.e-12)
  signals.append(np.sum(A*A,axis=0));stats.append(d)
 if not stats:
  d={};power(d,'loss',np.zeros((1,1)));d.update(mass=0,concentration=0);stats=[d];signals=[[0]]
 for k in stats[0]:
  vals=[a[k] for a in stats]
  out[k+'_min']=min(vals);out[k+'_mean']=np.mean(vals)
 s=np.array(signals).min(axis=0);summarize(out,'common',s)
 out['common_frac']=np.mean(s>1e-10)
 out['common_mass']=s.sum()/(np.sum(F*F)+1.e-12)
 return out

