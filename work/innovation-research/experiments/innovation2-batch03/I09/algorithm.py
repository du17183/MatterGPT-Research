from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.f=nn.Linear(N,16)
 def loss(self,x,y,r,z):
  # Relative token order from two successive positions, generated strictly as a training label
  a=self.f(z.softmax(-1)); valid=(r[:,1:]==2)&(r[:,:-1]==1)
  pos=a[:,1:][valid];pre=a[:,:-1][valid]
  return average(ce(z,y),y)+.1*F.softplus(-(pos-pre).mean(-1)).mean()
