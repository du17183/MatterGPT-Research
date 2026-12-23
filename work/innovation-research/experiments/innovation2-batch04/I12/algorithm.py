"""Compile causal horizon guard as a boolean tile bank, keeping SDPA shapes."""
from core import *
import inspect,textwrap
def bank(d,dev):
 i=torch.arange(d,device=dev)
 return i[None,:] <= (i+1)[:,None]
def install(loop):
 loop._tri=bank(loop.kv.depth,loop.depth_range.device)
 f=type(loop).transformer
 s=textwrap.dedent(inspect.getsource(f))
 line='causal=self.depth_range[:cap]<=index+1'
 assert s.count(line)==1
 env=dict(vars(sys.modules[f.__module__]))
 exec(s.replace(line,'causal=self._tri.index_select(0,index)[0,:cap]'),env)
 loop.transformer=env['transformer'].__get__(loop)
def unit(dev):
 d=417;z=bank(d,dev)
 for i in range(d):
  assert torch.equal(z[i],torch.arange(d,device=dev)<=i+1)
 return dict(equal=d,bytes=z.numel())
