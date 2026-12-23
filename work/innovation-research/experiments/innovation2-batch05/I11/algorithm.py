from core import *
import types
class Demand(dict):
 def __init__(self,loop,compile_fn):
  super().__init__(); self.loop=loop; self.make=compile_fn; self.charged=0.
 def __missing__(self,pair):
  t=time.perf_counter()
  # The eager warm-up writes one KV row (30+1). Save a conservative window.
  tensors=[v for v in vars(self.loop).values() if torch.is_tensor(v)]
  tensors.extend(c[..., :40,:] for c in self.loop.kv.cache)
  saved=[a.clone() for a in tensors]
  try:self.make(*pair)
  finally:
   for a,b in zip(tensors,saved):a.copy_(b)
  if tensors[0].is_cuda:torch.cuda.synchronize()
  self.charged+=time.perf_counter()-t
  return dict.__getitem__(self,pair)
def install(loop):
 assert not loop.graphs
 make=loop.compile;run=loop.run
 loop.graphs=Demand(loop,make)
 loop.compile=lambda cap,chunk: make(cap,chunk) if cap==112 else None
 def demand(*args,**kw):
  before=loop.graphs.charged
  st,rows=run(*args,**kw)
  delta=loop.graphs.charged-before
  st.update(lazy_capture=delta,wall_s=st['wall_s']-delta,capture_s=st['capture_s']+delta,caps=sorted(k[0] for k in loop.graphs))
  return st,rows
 loop.run=demand
def unit(dev):
 z=torch.arange(64,device=dev)
 q=types.SimpleNamespace(count=z.clone(),kv=types.SimpleNamespace(cache=[z.clone()[:,None]]))
 counter=[]
 def warm(cap,c):
  counter.append(cap);q.count.zero_();q.kv.cache[0][31]=0;q.graphs[cap,c]='hit'
 q.graphs=Demand(q,warm)
 for cap in (112,112,222,112):assert q.graphs[cap,8]=='hit'
 assert counter==[112,222] and torch.equal(z,q.count) and torch.equal(z,q.kv.cache[0][:,0])
 return dict(params=0,steps=0,misses=len(counter),restored=True)

