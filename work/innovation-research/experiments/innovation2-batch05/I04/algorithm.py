from core import *
class Method(Plain):
 # Explicitly unrolled contraction, no implicit Jacobian claims.
 def __init__(self,w):
  super().__init__(w);self.enc=nn.Linear(D,24);self.decode=nn.Linear(24,D)
  self.rec=nn.Parameter(torch.randn(24,24)*.2)
 def fixed(self,x):
  b=self.enc(x);h=torch.zeros_like(b);a=.65*self.rec/self.rec.abs().sum(0,keepdim=True).clamp_min(1)
  for _ in range(10):h=(b+h@a).tanh()
  return h
 def forward(self,x):return F.linear(x+.08*self.decode(self.fixed(x)),self.w)

