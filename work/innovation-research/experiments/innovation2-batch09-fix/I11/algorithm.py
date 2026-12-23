from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.f=nn.Sequential(nn.Linear(D*4,32),nn.GELU(),nn.Linear(32,D))
 def post(self,i,c):
  if i==5:
   z=torch.cat([normalize(c.hist[t]) for t in [1,2,3,5]],-1)
   c.h=c.h+.05*self.f(z)

