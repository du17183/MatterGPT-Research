from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.down=nn.ModuleList(nn.Linear(D,24) for _ in range(4));self.step=nn.Linear(24,24)
  self.out=nn.Linear(24,D);self.g=nn.Parameter(torch.zeros(3))
 def post(self,i,c):
  if 1<=i<=4:
   x=self.down[i-1](normalize(c.h))
   c.side=x if i==1 else torch.lerp(F.silu(self.step(c.side)),x,self.g[i-2].sigmoid())
   if i==4:c.h=c.h+.08*self.out(c.side)

