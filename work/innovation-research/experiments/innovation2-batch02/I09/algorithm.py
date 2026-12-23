from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.phase=nn.Linear(N,3)
 def loss(self,x,y,r,z):
  # no future input, target state obtained from grammar prefix
  keep=y>=0
  return average(ce(z,y),y)+.08*F.cross_entropy(self.phase(torch.where(F.one_hot(y[keep],N).bool(),z[keep].detach(),z[keep])),r[keep]-1)
