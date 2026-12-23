from core import *
class Method(Plain):
 """Feature subspaces interact within one time step, never across future tokens."""
 def __init__(self,w):
  super().__init__(w)
  self.proj=nn.Linear(64,49)
  self.out=nn.Linear(16,64,bias=False)
 def forward(self,x):
  h=x.unflatten(-1,(8,64))
  q,k,v,g=self.proj(h).split([16,16,16,1],-1)
  a=(q@k.transpose(-1,-2)/4).softmax(-1)
  return super().forward(x+(.1*self.out(a@v)*g.sigmoid()).flatten(-2))
