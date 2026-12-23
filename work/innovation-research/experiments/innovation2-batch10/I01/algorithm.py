from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.weight=nn.Parameter(torch.zeros(6,2,1,1,1))
 def post(self,i,c):
  if i<6:c.h=c.h+self.weight[i]*(c.h-c.x)

