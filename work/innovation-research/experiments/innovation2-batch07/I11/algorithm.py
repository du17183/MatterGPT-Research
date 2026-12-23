from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.gate=nn.Parameter(torch.full((2,1,1,D),.04))
 def mid(self,i,c):
  if i==4:
   y=c.lookup(c.q.flip(0),i).flip(0)
   c.att=c.att+self.gate*(y-c.att)

