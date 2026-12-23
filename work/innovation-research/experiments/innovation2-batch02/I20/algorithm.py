from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w)
  self.ang=nn.Linear(D,24)
  self.proj=nn.Linear(48,N,bias=False)
 def forward(self,x):
  y=self.ang(x)
  return super().forward(x)+.09*self.proj(torch.cat([torch.sin(y),torch.cos(y)],-1))
