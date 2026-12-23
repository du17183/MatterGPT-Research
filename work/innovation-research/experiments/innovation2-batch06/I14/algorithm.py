from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.pole=nn.Parameter(torch.linspace(-.6,-.03,8)[None,None,:,None,None].repeat(2,1,1,1,1))
  self.out=nn.Linear(D,8)
 def mid(self,i,c):
  if i==4:
   key=torch.arange(c.values[i].size(-2),device=c.h.device)
   s=self.pole*0+F.softplus(self.pole)
   p=(s*key).masked_fill(~c.valid(),-torch.inf).softmax(-1)
   smooth=p@c.values[i]
   g=self.out(normalize(c.x)).sigmoid().transpose(-2,-1).unsqueeze(-1)
   c.att=c.att+.045*unhead(g*smooth)

