from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.w=nn.Parameter(torch.zeros(32,32))
 def pre(self,i,c):
  if i==4:
   h=normalize(c.x).unflatten(-1,(16,32))
   c.v=c.v+(h@self.w).flatten(-2)

