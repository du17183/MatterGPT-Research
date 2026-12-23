from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.g=nn.Parameter(torch.full((2,1,1,8,1),.015))
 def mid(self,i,c):
  if i==5:
   other=c.lookup(c.q,2)
   c.att=c.att+(self.g*(other-c.att).unflatten(-1,(8,64))).flatten(-2)

