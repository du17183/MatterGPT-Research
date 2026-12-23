from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.a=nn.Linear(D,96,bias=False);self.b=nn.Linear(96,D,bias=False)
 def code(self,w):
  s=w.abs().mean().clamp_min(1e-6)
  return w+(s*(w/s).round().clamp(-1,1)-w).detach()
 def forward(self,x):
  u=F.gelu(F.linear(x,self.code(self.a.weight)))
  return F.linear(x+.08*F.linear(u,self.code(self.b.weight)),self.w)

