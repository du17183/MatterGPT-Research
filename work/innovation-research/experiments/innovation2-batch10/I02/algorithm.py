from backbone import *
class Method(Adapter):
 def __init__(self):
  super().__init__();self.scale=nn.Parameter(torch.full_like(self.b.weight,.015))
 def post(self,i,c):
  if i==3:
   w=self.b.weight
   if self.training:
    t=torch.randn(D+24,device=w.device);t=t.sign()*t.abs().sqrt()
    w=w+self.scale*(t[:D,None]*t[None,D:])
   c.h=c.h+.04*F.linear(F.gelu(self.a(normalize(c.h))),w)

