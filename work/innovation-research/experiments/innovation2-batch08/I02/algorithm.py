from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.gate=nn.Sequential(nn.Linear(D,12),nn.Linear(12,2048,bias=False))
 def ff(self,i,c):
  if i==4:c.act=c.act*(1+.045*F.silu(self.gate(c.ff_in)))

