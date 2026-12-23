from core import *
import inspect,textwrap
def install(loop):
 f=type(loop).step
 s=textwrap.dedent(inspect.getsource(f))
 a=s.index('    k=torch.topk');b=s.index('    vals,idx=',a)
 # endpoints may be followed by EOS, images and indices never co-occur
 assert len(loop.d.g.indices)+1<=50 and len(loop.d.g.labels)<=50
 env=dict(vars(sys.modules[f.__module__]))
 exec(s[:a]+s[b:],env)
 loop.step=env['step'].__get__(loop)
def unit(dev):
 d=read(S);limit=max(len(d['indices'])+1,len(d['labels']))
 assert limit<=50
 for k in range(1,limit+1):
  scores=torch.randn(6,N,device=dev);scores[:,k:]=-torch.inf
  gate=scores.topk(50).values[:,-1:]
  assert torch.equal(scores,scores.masked_fill(scores<gate,-torch.inf))
 return dict(largest=limit)
