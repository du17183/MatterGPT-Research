from core import *
class Method(Plain):
 def loss(self,x,y,r,z):
  v=ce(z,y);p=(-v).exp()
  return average(v*(1+.3*(1-p).square()),y)
