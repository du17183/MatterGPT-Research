from backbone import *
class Method(Adapter):
 def __init__(self):
  super().__init__();self.register_buffer('lanes',(torch.rand(6,1,24)>.33).float()/.67)
 def post(self,i,c):
  if i==3:
   j=(torch.arange(c.h.shape[1],device=c.h.device)+getattr(self,'offset',0))%6
   c.h=c.h+.04*self.b(F.gelu(self.a(normalize(c.h)))*self.lanes[j])

