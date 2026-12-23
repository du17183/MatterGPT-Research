from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.map=nn.Linear(64,8,bias=False);self.g=nn.Parameter(torch.ones(2,1,8,1,1)*.02)
 def mid(self,i,c):
  if i==4:
   phi=lambda t:F.elu(self.map(t))+1
   p=phi(heads(c.q))@phi(c.keys[i]).transpose(-2,-1)
   p=p*c.valid()
   y=p@c.values[i]/p.sum(-1,keepdim=True).clamp_min(1e-6)
   c.att=c.att+unhead(self.g*y)

