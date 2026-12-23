from core import *
class Method(Plain):
 """Attention through a learned, approximately doubly stochastic transport."""
 def __init__(self,w):
  super().__init__(w)
  self.transport=nn.Linear(D,64)
  self.out=nn.Linear(64,64,bias=False)
 def forward(self,x):
  p=self.transport(x).unflatten(-1,(8,8)).clamp(-8,8).exp()
  for _ in range(3):
   p=p/p.sum(-1,keepdim=True);p=p/p.sum(-2,keepdim=True)
  y=x.unflatten(-1,(8,64))
  return super().forward(x+.08*self.out(p@y-y).flatten(-2))
