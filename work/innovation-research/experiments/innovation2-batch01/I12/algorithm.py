from core import *
def fused(cache,index,k,v):
 cache.index_copy_(4,index+1,torch.stack((k,v)))
def install(loop):
 import inspect,textwrap
 fn=type(loop).transformer
 scope=vars(sys.modules[fn.__module__]).copy()
 scope['write_kv']=fused
 code=textwrap.dedent(inspect.getsource(fn))
 old="keys.index_copy_(3,index+1,k)\n        values.index_copy_(3,index+1,v)"
 assert old in code
 exec(code.replace(old,"write_kv(cache,index,k,v)"),scope)
 loop.transformer=scope['transformer'].__get__(loop)
def unit(dev):
 c=torch.zeros(2,2,6,8,31,64,device=dev);d=c.clone()
 for j in [0,12,29]:
  k,v=torch.randn(2,2,6,8,1,64,device=dev)
  fused(c,torch.tensor([j],device=dev),k,v);d[:,:,:,:,j+1:j+2].copy_(torch.stack((k,v)))
 assert torch.equal(c,d)
 return dict(equal_elements=c.numel())
