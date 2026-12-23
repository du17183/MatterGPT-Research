from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.register_buffer('proj',torch.eye(D))
 def prepare(self,d):
  m=d['y'][:192]>=0;x=d['x'][:192][m];mu=x.mean(0)
  cov=(x-mu).T@(x-mu)/len(x)
  s,u=torch.linalg.eigh(cov)
  self.proj.copy_(u@torch.diag((s.clamp_min(0)+.5).rsqrt())@u.T)
 def forward(self,x):
  return super().forward(.97*x+.03*x@self.proj)
