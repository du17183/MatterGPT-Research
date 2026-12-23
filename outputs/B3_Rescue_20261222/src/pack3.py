from solver import *
import solver
class Pack:
 def __init__(self,c):
  self.c=c;k=c.k;l=c.n-1;e=len(c.U)
  self.idx=np.tile(np.arange(3),(c.d+1,1));self.axis=np.arange(3*l)%3
  self.h=np.arange(3*l);self.row=c.ncyc+self.h//3
  self.idx[k+1+self.h,self.axis]=3+self.h
  self.by=np.arange(k+1,c.d+1)
  self.src=np.r_[0,1,2,self.axis]
  self.pat=np.empty((e,3+3*l));self.pat[:c.ncyc]=c.c0[:,self.src]
 def arcs(self,pts):
  c=self.c;k=c.k
  self.pat[c.ncyc:]=pts[0,k:].reshape(-1,3)[:,self.src]
  self.pat[self.row,3+self.h]=pts[self.by,self.by-1]
  bank=c.U@self.pat
  return np.ascontiguousarray(np.take(bank,self.idx,axis=1).transpose(1,0,2))
 def geom(self,c,pts,method):
  a=self.arcs(pts)
  M=np.empty((len(pts),3,3))
  for j,h in enumerate(c.group):M[:,j,j]=pts[:,h]
  for i,j in [(0,1),(0,2),(1,2)]:
   q=c.M[i,j]/np.sqrt(c.M[i,i])/np.sqrt(c.M[j,j])
   M[:,i,j]=q*np.sqrt(M[:,i,i])*np.sqrt(M[:,j,j])
   M[:,j,i]=M[:,i,j]
  g=((a@M)@a.transpose(0,2,1))[:,c.i,c.j]
  if len(c.pairs):
   z=np.zeros((len(M),c.n,3))
   for v,p,j,sg in c.tree.plans:
    z[:,v]=z[:,p]+a[:,j] if sg>0 else z[:,p]-a[:,j]
   w=z@c.L;delta=w[:,c.pairs[:,0]]-w[:,c.pairs[:,1]]
   r=np.sum(delta**2,axis=2)**.5
  else:r=np.empty((len(M),0))
  return g,r
class Triple(Pack):
 def arcs(self,pts):
  c=self.c;k=c.k
  self.pat[c.ncyc:]=pts[0,k:].reshape(-1,3)[:,self.src]
  self.pat[self.row,3+self.h]=pts[self.by,self.by-1]
  blocks=np.ascontiguousarray(self.pat.reshape(len(c.U),-1,3).transpose(1,0,2))
  bank=(c.U@blocks).transpose(1,0,2).reshape(len(c.U),-1)
  return np.ascontiguousarray(np.take(bank,self.idx,axis=1).transpose(1,0,2))
class PackedMap(MapExact):
 def __init__(self,opt,dec):
  super().__init__(opt,dec);self.c.pack=Pack(self.c)
class TripleMap(MapExact):
 def __init__(self,opt,dec):
  super().__init__(opt,dec);self.c.pack=Triple(self.c)
def pg(c,pts,method):return c.pack.geom(c,pts,method)
pm=bind(direct,MapExact=PackedMap,geometry=pg)
tm=bind(direct,MapExact=TripleMap,geometry=pg)
def method(a):return {'Pack':pm,'Pack3':tm}.get(a,direct)
def check():
 with open('raw/pack3.csv','w') as f:
  for case in cases():
   x,opt,meta=get(case);q=TripleMap(opt,dec);c=q.c
   lo,hi=np.array(opt['bounds']).T
   with np.load(case[4]/'native.npz') as t:
    xx=t['x'];vals=t['objectives'].reshape(-1,len(x)+1);grad=t['g']
   counts=Counter()
   for j,z in enumerate(xx):
    st=steps(z,lo,hi,opt['epsilon'])
    pts=np.repeat(z[None,:],len(x)+1,axis=0);np.fill_diagonal(pts[1:],st)
    a=c.pack.arcs(pts);b=c.U@materialize(c,pts,'Y')[1]
    v=qn(q,*pg(c,pts,'Y'));g=(v[1:]-v[0])/(st-z)
    counts.update(arc=int(diff(a,b).sum()),nelem=int(a.size),value=int(diff(v,vals[j]).sum()),grad=int(diff(g,grad[j]).sum()))
   record(f,meta|dict(fg=len(xx),physical=len(xx)*(len(x)+1),**counts))
def test():
 arms=['Replay','QY','Pack','Pack3','Col']
 seq=cases();rng=random.Random(967322)
 x,opt,_=get(seq[0])
 for a in arms:method(a)(a,'native',dec,x,opt)
 with open('raw/pack_time.csv','w') as f:
  for rep in range(3):
   rng.shuffle(seq)
   for case in seq:
    x,opt,meta=get(case);prs=['native','hard'];rng.shuffle(prs)
    for pr in prs:
     rng.shuffle(arms);ref=case[5][pr]
     for a in arms:
      t=clock();u=process_time()
      _,h=method(a)(a,pr,dec,x,opt)
      cpu=process_time()-u;dt=clock()-t
      errors=[k for k in keys if h[k]!=ref[k]]
      record(f,meta|dict(arm=a,protocol=pr,rep=rep,wall_s=dt,core_s=cpu,exact=int(not errors),differ='|'.join(errors))|{k:h[k] for k in keys})
   print(rep,flush=True)
if __name__=='__main__':
 dec=core.SLICES(relax_model='none')
 (check if sys.argv[1]=='fixed' else test)()
