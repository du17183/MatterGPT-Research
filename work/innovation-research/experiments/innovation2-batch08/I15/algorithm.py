from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.gate=nn.Parameter(torch.full((2,1,1,D),.035))
 def post(self,i,c):
  if i==5:
   u=torch.stack([normalize(c.hist[j]) for j in (1,2,3,4,5)],0)
   med=u.sort(0).values[2]
   c.h=c.h+self.gate*(med-normalize(c.h))

