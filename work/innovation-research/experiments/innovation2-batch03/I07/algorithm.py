from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.register_buffer('origin',w.clone())
 def loss(self,x,y,r,z):
  d=self.w-self.origin
  # Protect old prototype geometry in the update orthogonal complement.
  g=self.w@self.w.T-self.origin@self.origin.T
  return average(ce(z,y),y)+2*g.square().sum()/N
