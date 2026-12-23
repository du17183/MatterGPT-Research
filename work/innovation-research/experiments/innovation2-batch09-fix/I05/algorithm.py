from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.gamma=nn.Parameter(torch.zeros(2,1,1,8,1))
 def mid(self,i,c):
  if i==4:
   u=c.att.unflatten(-1,(8,64))
   g=u.norm(dim=-1,keepdim=True)
   c.att=(u*(1+self.gamma*(g/g.mean(-2,keepdim=True).clamp_min(1e-6)-1))).flatten(-2)

