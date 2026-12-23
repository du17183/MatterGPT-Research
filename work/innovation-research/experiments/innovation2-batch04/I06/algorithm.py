from core import *
class Method(Plain):
 def loss(self,x,y,r,z):
  m=(y>=0)&(ce(z,y).detach()>.1)
  return average(ce(z,y),y)+.0002*(z.logsumexp(-1).square()*m).sum()/(y>=0).sum()
