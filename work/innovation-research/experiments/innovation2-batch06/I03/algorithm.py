from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.g=nn.Parameter(torch.ones(2,1,1,D)*.012)
 def pre(self,i,c):
  if i==0:c.anchor=c.v
  if i in (3,5):c.v=c.v+self.g*(c.anchor-c.v)

