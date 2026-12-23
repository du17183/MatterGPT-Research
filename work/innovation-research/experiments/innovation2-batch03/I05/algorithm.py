from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.g=nn.Linear(D,48)
  self.W=nn.Parameter(torch.randn(6,6,8)*.03);self.O=nn.Linear(6,N)
 def forward(self,x):
  state=x.new_ones(*x.shape[:-1],6)
  for h in self.g(x).chunk(6,-1):
   state=torch.tanh(state+torch.einsum('...i,ijk,...k->...j',state,self.W,h))
  return super().forward(x)+.08*self.O(state)
