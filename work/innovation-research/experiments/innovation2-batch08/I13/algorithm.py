from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.aux=nn.Parameter(torch.full((2,1,1,D),.023))
 def post(self,i,c):
  if i==4:
   # Third-order backward difference along depth
   jerk=c.h-3*c.hist[4]+3*c.hist[3]-c.hist[2]
   c.h=c.h-self.aux*jerk

