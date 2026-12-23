from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.register_buffer('a',torch.randn(D,24)/math.sqrt(D));self.register_buffer('b',torch.randn(24,D)/math.sqrt(24))
  self.down=nn.Parameter(torch.ones(3,24)*.2);self.up=nn.Parameter(torch.zeros(3,D))
 def pre(self,i,c):
  if i in (2,3,4):c.v=c.v+((normalize(c.x)@self.a*self.down[i-2])@self.b)*self.up[i-2]

