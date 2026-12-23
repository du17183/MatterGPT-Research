from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.u=nn.Linear(D,24);self.y=nn.Linear(24,D)
 def post(self,i,c):
  if i==5:
   # generalised power mean over a set of depth increments, p fixed to 3.
   r=torch.stack([c.hist[k]-c.hist[k-1] for k in [1,2,3,4,5]])
   t=F.softplus(self.u(normalize(r)))
   c.h=c.h+.04*self.y(t.pow(3).mean(0).clamp_min(1e-6).pow(1/3))

