from core import *
class Method(Plain):
 def loss(self,x,y,r,z):
  sel=y>=0; c=F.one_hot(y[sel],N).float()
  return average(ce(z,y),y)+.25*(z[sel].softmax(-1)-c).square().sum(-1).mean()
