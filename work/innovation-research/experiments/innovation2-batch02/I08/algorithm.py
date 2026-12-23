from core import *
class Method(Plain):
 def loss(self,x,y,r,z):
  # Integrated squared survival error
  good=y>=0;risk=z.softmax(-1)[...,V['<']]*good
  cum=(1-risk.clamp(max=.999999)).log().cumsum(1).exp()
  prior=(r==1)&(y!=V['<'])
  return average(ce(z,y),y)+.12*((cum-prior.float()).square()*(r==1)).sum()/(r==1).sum()
