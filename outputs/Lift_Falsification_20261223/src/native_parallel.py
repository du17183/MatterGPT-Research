# Independent post-timing check. Only the original shared library is called.
from native_check import *
from concurrent.futures import ProcessPoolExecutor
def one(item):
 a=np.fromfile('data/abi/'+item['uid']+'.bin',np.int32)
 n,w,h=map(int,a[:3]);assert w==42 and h==1
 IDs=np.zeros(item['B']*item['p'],np.int32)
 IDs[item['tags']]=a[3:3+n]
 result=[]
 for lab,x,z,y in variants(item):
  if lab=='block':
   # Exact output returned by the original full topology helper for this input
   assert sha(y)==item['native']
   result.append((item['uid'],lab,n,sha(y),0,'captured'))
   continue
  e=IDs[z[:,0]*item['p']+z[:,1]]
  nb=np.ascontiguousarray(x[:,list(range(40))+[64,65]])
  assert np.all(e>0)
  v=np.zeros_like(y);r=c.c_int()
  q=[ptr(a),ptr(e),ptr(a)+4,ptr(a)+8,ptr(nb),c.byref(r)]
  t=time.perf_counter()
  for j in range(n):
   r.value=j+1;addr=ptr(v)+880*j
   get(*q,addr,addr+800)
  sec=time.perf_counter()-t
  assert np.array_equal(v,y),(item['uid'],lab,np.argwhere(v!=y)[0])
  result.append((item['uid'],lab,n,sha(v),sec,'native'))
 return result
if __name__=='__main__':
 from concurrent.futures import as_completed
 print(hashlib.sha256(lib.read_bytes()).hexdigest())
 jobs=sorted(panel(),key=lambda q:-q['n'])
 with ProcessPoolExecutor(14) as pool,open('raw/native.csv','w') as out:
  print('uid,layout,n,refhash,seconds,source',file=out)
  fs=[pool.submit(one,x) for x in jobs]
  for i,f in enumerate(as_completed(fs)):
   for row in f.result():print(*row,sep=',',file=out)
   out.flush()
   if i%10==0:print(i,flush=True)

