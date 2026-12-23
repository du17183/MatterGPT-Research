from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.scale=nn.Parameter(torch.ones(2,1,1,8,1)*8);self.mix=nn.Parameter(torch.full((2,1,1,8,1),.03))
 def pre(self,i,c):
  if i==3:
   def qn(v):
    h=v.unflatten(-1,(8,64))
    return (h+self.mix*(self.scale*F.normalize(h,dim=-1)-h)).flatten(-2)
   c.q=qn(c.q);c.k=qn(c.k)

