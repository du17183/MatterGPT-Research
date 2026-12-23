from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.key=nn.Parameter(torch.randn(2,1,1,D)*.022);self.out=nn.Parameter(torch.zeros(2,1,1,D))
 def mid(self,i,c):
  if i==5:
   # A separately learned null message can absorb the attention update.
   p=(self.key*normalize(c.x)).sum(-1,keepdim=True).sub(4).sigmoid()
   c.att=c.att+(self.out-c.att)*p

