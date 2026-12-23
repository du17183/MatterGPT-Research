from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.k=nn.Parameter(torch.ones(2,1,1,D));self.v=nn.Parameter(torch.ones(2,1,1,D));self.ffn=nn.Parameter(torch.ones(2,1,1,4*D))
 def pre(self,i,c):
  if i==4:c.k=c.k*self.k;c.v=c.v*self.v
 def ff(self,i,c):
  if i==4:c.act=c.act*self.ffn

