from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.f=nn.Linear(D,96);self.res=nn.Linear(48,N,bias=False)
 def forward(self,x):
  u,v=self.f(x).chunk(2,-1)
  return super().forward(x)+.15*self.res(u*v)
