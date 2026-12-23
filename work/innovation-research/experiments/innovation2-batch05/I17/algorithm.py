from core import *
from risk import Risk
class Classifier(Risk):
 def __init__(self,d):
  super().__init__();self.register_buffer('probs',torch.zeros(2,d));self.register_buffer('prior',torch.zeros(()))
  self.t=nn.Parameter(torch.tensor(-1.));self.c=nn.Parameter(torch.zeros(()))
 def setup(self,x,y):
  for j in [0,1]:
   u=(x[y==j]>0).float()
   self.probs[j]=(u.sum(0)+1)/(u.size(0)+2)
  self.prior.copy_(y.mean().logit())
 def forward(self,x):
  a=(x>0).float();s=a@self.probs.log().T+(1-a)@torch.log1p(-self.probs).T
  return self.prior+self.t.sigmoid()*(s[:,1]-s[:,0])+self.c

