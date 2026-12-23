from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.A=nn.Parameter(torch.randn(2,D,4)*.075);self.B=nn.Parameter(torch.randn(2,4,D)*.075)
 def pre(self,i,c):
  if i==4:
   a,b=(self.A@self.B).unbind()
   c.v=c.v+normalize(c.x)@(a*b).T

