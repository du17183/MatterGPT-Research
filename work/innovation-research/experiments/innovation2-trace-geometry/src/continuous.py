"""Additional sensitivity after finite screen. No change to the release screen or selection."""
from envelope import *
from score import which
from concurrent.futures import ProcessPoolExecutor
def norm(a):return np.linalg.norm(a,axis=-1)
class Band:
 def __init__(self,s,t):
  self.s=s;self.t=t;self.M=s.lattice.matrix;self.f=s.frac_coords
  r=self.r=strict()._get_reduced_structure(t,True,True);self.rad=site_radius(r);self.smallest=np.linalg.svd(r.lattice.matrix,compute_uv=False).min()
  self.rl=ll=np.array(r.lattice.abc);self.ang=np.radians(r.lattice.angles)
  lim=ll.max()*1.05*np.exp(.10001)
  N=np.ceil(np.linalg.norm(s.lattice.inv_matrix,axis=0)*lim).astype(int)
  U=np.array(list(itertools.product(*(range(-n,n+1)for n in N))))
  # A unimodular basis has primitive rows.
  self.U=U[np.gcd.reduce(U,axis=1)==1]
  a,b=list(s.species),list(r.species)
  self.i=min(range(len(a)),key=lambda k:a.count(a[k]))
  self.mask=np.array([[x==y for y in b]for x in a])
 def anchor(self,u,c,h,bounds):
  i=self.i;inv=np.linalg.inv(u);r=self.r
  df=(self.df-self.df[i])@inv
  f=(self.f-self.f[i])@inv+c*df
  pad=h*norm(df@r.lattice.matrix)
  for j in np.flatnonzero(self.mask[i]):
   dist=r.lattice.get_all_distances(f,r.frac_coords-r.frac_coords[j])
   ok=self.mask & (dist<=2*self.rad+eps+pad[:,None]);ok[i]=False;ok[i,j]=True
   if not ok.any(axis=0).all()or not ok.any(axis=1).all():continue
   if not ok[linear_sum_assignment(1-ok)].all():continue
   # If at most one species-compatible assignment and one image per site
   # can survive, use the matcher's zero-mean displacement condition as well.
   if ok.sum()!=len(f) or 4*self.rad+2*pad.max()+eps>=self.smallest:return True
   idx=np.argmax(ok,axis=1)
   mid=pbc_shortest_vectors(r.lattice,f,r.frac_coords-r.frac_coords[j])[np.arange(len(f)),idx]
   centered=mid-mid.mean(axis=0)
   der=df@r.lattice.matrix;der-=der.mean(axis=0)
   if (norm(centered)>self.rad+h*norm(der)+eps).any():continue
   # In the actual average metric, interval-bound every entry and use an
   # interval determinant to upper-bound the admissible fractional error.
   invref=r.lattice.inv_matrix
   xc=centered@invref; dr=abs(der@invref)*h
   zz=xc[:,:,None]*xc[:,None,:]
   ze=abs(xc[:,:,None])*dr[:,None,:]+dr[:,:,None]*abs(xc[:,None,:])+dr[:,:,None]*dr[:,None,:]
   gl,gh=bounds
   lb=np.minimum.reduce([(zz+sg*ze)*m for m in (gl,gh)for sg in (-1,1)]).sum((1,2))
   def prod(a,b,d):return [x*y*z for x in a for y in b for z in d]
   G=lambda i,j:(gl[i,j],gh[i,j])
   det=max(prod(G(0,0),G(1,1),G(2,2)))+2*max(prod(G(1,2),G(0,2),G(0,1)))
   for a0,(a1,a2)in enumerate(pairs3):det-=min(prod(G(a0,a0),G(a1,a2),G(a1,a2)))
   if lb.max()<=.01*(max(0.,det+eps)/len(r)**2)**(1/3)+eps:return True
  return False
 def possible(self,c,h):
  m=np.exp(self.b*c)[:,None]*self.M
  v=self.U@m
  # Each vector varies by at most the sum of rowwise deviations.
  dz=abs(self.U)@(norm(m)*np.expm1(abs(self.b)*h))+1.e-9
  ll=norm(v)
  opts=[np.flatnonzero((ll+dz>=L/1.05-eps)&(ll-dz<=1.05*L+eps))for L in self.rl]
  if not all(len(x)for x in opts):return 0
  err=np.where(ll>dz,np.arcsin(np.minimum(1,dz/np.maximum(ll,1.e-14))),np.pi)
  for ix in itertools.product(*opts):
   u=self.U[list(ix)]
   if abs(round(np.linalg.det(u)))!=1:continue
   for angle,(a,b) in zip(self.ang,pairs3):
    k,j=ix[a],ix[b]
    alpha=math.acos(np.clip((v[k]@v[j])/(ll[k]*ll[j]),-1.,1.))
    if abs(alpha-angle)>np.radians(2)+err[k]+err[j]+eps:break
   else:
    inds=list(ix)
    lo=(ll[inds]-dz[inds]+self.rl)/2;hi=(ll[inds]+dz[inds]+self.rl)/2
    if np.min(lo)<=0:return 2
    gl=np.diag(lo**2);gh=np.diag(hi**2)
    for ang,(a,b)in zip(self.ang,pairs3):
     k,j=ix[a],ix[b]
     middle=(math.acos(np.clip((v[k]@v[j])/(ll[k]*ll[j]),-1.,1.))+ang)/2
     spread=(err[k]+err[j])/2
     vals=[x*y*math.cos(t)for x in (lo[a],hi[a]) for y in (lo[b],hi[b]) for t in (max(0.,middle-spread),min(np.pi,middle+spread))]
     gl[a,b]=gl[b,a]=min(vals);gh[a,b]=gh[b,a]=max(vals)
    if self.anchor(u,c,h,(gl-eps,gh+eps)):return 2
  return 0
 def check(self,q,hits):
  self.b=np.log(norm(q[:3])/norm(self.M));self.df=q[3:]-self.f
  assert np.max(abs(self.b))<.100001 and np.allclose(self.M*np.exp(self.b)[:,None],q[:3],rtol=1e-10,atol=1e-10)
  if len(self.s)!=len(self.r):return 'unresolved',None
  if hits:
   for h in hits:assert self.possible(h,0),h
   return 'grid',hits[0]
  if np.max(abs(self.b))+abs(self.df).max()<1e-14:return 'excluded',None
  todo=[(0.,1.,0)];border=False;tests=0
  while todo:
   c,h,d=todo.pop()
   if not self.possible(c,h):continue
   if d>=5 and tests<40:
    p=Structure(np.exp(c*self.b)[:,None]*self.M,self.s.species,self.f+c*self.df);tests+=1
    if all(pair(strict(),p,self.t)) and valid(p):return 'witness',c
   if d>=10:
    border=True;continue
   todo.extend([(c-h/2,h/2,d+1),(c+h/2,h/2,d+1)])
  return ('unresolved' if border else 'excluded'),None
def run(job):
 j,i,s,t,actions,options,hits=job
 obj=Band(s,t);rows=[]
 for a,q in zip(actions,options):
  if not a.endswith('.+1.000'):continue
  name=a.rsplit('.+',1)[0]
  status,alpha=obj.check(q,[v for k,v in hits if k==name])
  rows.append(dict(wave=j,id=i,ray=name,family=which(a),status=status,alpha=alpha))
 return rows
if __name__=='__main__':
 assert os.environ['CUDA_VISIBLE_DEVICES']=='';check('options.sha256')
 for j in (45,46):
  scores=read(R/f'W{j}_scores.csv');miss={r['id']for r in scores if r['action']=='base' and not int(r['strict'])}
  keys=load(A/f'W{j}_actions.json');tr=np.load(A/f'W{j}_options.npz')
  jobs=[]
  for i,s,t in cases(j):
   if i not in miss:continue
   hits=[(r['action'].rsplit('.',2)[0],float(r['action'].split('.',2)[-1]))for r in scores if r['id']==i and '.'in r['action']and int(r['strict'])]
   jobs.append((j,i,s,t,keys[i],tr[i],hits))
  with ProcessPoolExecutor(max_workers=9) as p:
   rows=[r for group in p.map(run,jobs) for r in group]
  emit(R/f'W{j}_continuous.csv',rows)
  print(j,len(rows),collections.Counter(r['status']for r in rows),flush=True)
