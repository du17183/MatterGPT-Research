from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.mix=nn.Parameter(torch.full((2,1,1,D),.018))
 def pre(self,i,c):
  if i==4:c.q=c.q+self.mix*(c.lag(1,3)-c.q)

