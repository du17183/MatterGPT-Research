from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.weight=nn.Parameter(torch.ones(5,2,1,1,D)*.01)
 def post(self,i,c):
  if i==5:
   # Max-plus depth path and depth-of-arrival code.
   v=torch.stack([c.hist[k]-c.hist[k-1] for k in [1,2,3,4,5]])
   z=(v+self.weight).amax(0)-v.amax(0)
   c.h=c.h+z

