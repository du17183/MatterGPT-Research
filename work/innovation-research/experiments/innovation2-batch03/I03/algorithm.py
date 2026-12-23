from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.A=nn.Parameter(torch.zeros(16,16));self.B=nn.Parameter(torch.randn(32,32)*.1)
 def forward(self,x):
  z=x.unflatten(-1,(16,32))
  return super().forward(x+(self.A@z@self.B).flatten(-2))
