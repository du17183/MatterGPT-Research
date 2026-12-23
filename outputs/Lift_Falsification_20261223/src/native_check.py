from check import *
import time
lib=Path(os.environ['X'])/'local_runs/run-fetch-resumed/assets/SLICES-v4.0.2/src/slices/_vendor/gfnff/libgfnff.so.0.1.1'
get=getattr(c.CDLL(str(lib)),'__gfnff_ini2_MOD_getring36')
get.argtypes=[c.c_void_p]*8;get.restype=None
def run(items):
 with open('raw/native.csv','w') as out:
  print('uid,layout,n,refhash,seconds',file=out)
  print(hashlib.sha256(lib.read_bytes()).hexdigest())
  for i,item in enumerate(items):
   a=np.fromfile('data/abi/'+item['uid']+'.bin',np.int32)
   n,w,h=map(int,a[:3]);assert w==42 and h==1
   IDs=np.zeros(item['B']*item['p'],np.int32)
   IDs[item['tags']]=a[3:3+n]
   for lab,x,z,y in variants(item):
    e=IDs[z[:,0]*item['p']+z[:,1]]
    nb=np.ascontiguousarray(x[:,list(range(40))+[64,65]])
    assert np.all(e>0)
    v=np.zeros_like(y); r=c.c_int()
    q=[ptr(a),ptr(e),ptr(a)+4,ptr(a)+8,ptr(nb),c.byref(r)]
    t=time.perf_counter()
    for j in range(n):
     r.value=j+1;addr=ptr(v)+880*j
     get(*q,addr,addr+800)
    sec=time.perf_counter()-t
    if not np.array_equal(v,y):
     loc=np.argwhere(v!=y)[0]
     raise ValueError((item['uid'],lab,loc.tolist(),v[tuple(loc)],y[tuple(loc)]))
    print(item['uid'],lab,n,sha(y),sec,sep=',',file=out,flush=True)
   if i%5==0:print(i,item['uid'],flush=True)
if __name__=='__main__':run(panel())

