from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.a=nn.Linear(2*D,24);self.b=nn.Linear(24,D)
 def post(self,i,c):
  if i==5:
   j=(torch.arange(c.h.shape[1],device=c.h.device)+getattr(self,'offset',0))%6
   u=c.hist[2].flip(0);z=c.h
   left=j[None,:,None,None]<3
   partner=torch.where(left,u,c.hist[2])
   c.h=c.h+.04*self.b(F.gelu(self.a(torch.cat([normalize(z),normalize(partner)],-1))))

