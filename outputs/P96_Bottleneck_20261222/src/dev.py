from bridge import *
import random
from slices._vendor.gfnff.calculator import _lib
name=['Ref','Walk','Stop','One','Join','Index']
def compare(seed=20261222):
 rng=random.Random(seed)
 native=getattr(_lib,sym);alt=getattr(shim,sym)
 for h in [native,alt]:h.argtypes=[ct.c_void_p]*8;h.restype=None
 count=0
 def verify(tag,p,roots,expected=None):
  nonlocal count
  n,w=p.shape
  v=np.array([n,w,1,1],np.int32);at=np.full(n,6,np.int32)
  y=np.zeros((len(roots),220),np.int32)
  def invoke(fn):
   for j,r in enumerate(roots):
    v[3]=r
    fn(v.ctypes.data,at.ctypes.data,v.ctypes.data+4,v.ctypes.data+8,p.ctypes.data,v.ctypes.data+12,y[j].ctypes.data,y[j].ctypes.data+800)
  if expected is None:invoke(native);expected=y.copy()
  for i in range(1,len(name)):
   y.fill(-999);begin(i);invoke(alt);d=finish()
   bad=(y!=expected)
   record(out,dict(tag=tag,n=n,w=w,arm=name[i],rows=len(roots),mismatch=int(bad.any(axis=1).sum()),fields=int(bad.sum()),**d))
   if bad.any():
    j=np.where(bad.any(axis=1))[0][0];np.savez('raw/witness.npz',p=p,root=roots[j],got=y[j],ref=expected[j]);print('FAIL',tag,roots[j],name[i],np.where(bad[j])[0][:10],flush=True);raise AssertionError
   assert d['fallback']==0
  count+=len(roots)
 with open('raw/roots.csv','w') as out:
  for f in sorted(Path('raw/abi').glob('*.bin')):
   n,w,h,a,p,y=batch(f);verify(f.stem,p,list(range(1,n+1)),y[:,1:])
  print('actual matched',count,flush=True)
  for k in range(160):
   n=rng.randrange(3,17);p=np.zeros((n,42),np.int32)
   for j in range(n):
    d=rng.randint(0,min(n,6))
    p[j,-1]=d;p[j,:d]=[rng.randint(1,n) for i in range(d)]
   if k%13==0:p[0,-2]=1
   verify('random'+str(k),p,list(range(1,n+1)))
  for k in (2,3,4,5,6,7,8,9,10):
   n=k;p=np.zeros((n,42),np.int32)
   for j in range(n):
    p[j,-1]=n-1;p[j,:n-1]=[i+1 for i in range(n) if i!=j]
   verify('dense'+str(n),p,list(range(1,n+1)))
  # 6^3 identical raw triples hit 500 across repeated passes
  p=np.zeros((6,42),np.int32)
  for i in range(3):p[i,-1]=6;p[i,:6]=(i+1)%3+1
  verify('parallel',p,[1,2,3])
  print('total matched',count,flush=True)
def helper():
 refs={r['id']:r for r in csv.DictReader(open('raw/native_repeat.csv'))}
 seq=sorted(Path('raw/profile').glob('*.nbf'));rng=random.Random(27701)
 with open('raw/development.csv','w') as f:
  for rep in range(3):
   rng.shuffle(seq)
   for p in seq:
    x=p.read_text();a=list(range(int(rep!=0),len(name)));rng.shuffle(a)
    for ix,i in enumerate(a):
     begin(i);t=clock();r=run_gfnff_helper(x);elapsed=clock()-t;d=finish()
     ok=int(refs[p.stem]['hashes']=='/'.join(signature(r)))
     record(f,dict(id=p.stem,rep=rep,order=ix,arm=name[i],helper=elapsed,match=ok,**d))
     f.flush()
     assert ok and d['calls']==int(x.split()[0]) and d['fallback']==0
   print(rep,flush=True)
if __name__=='__main__':
 if sys.argv[1]=='verify':compare()
 else:helper()
