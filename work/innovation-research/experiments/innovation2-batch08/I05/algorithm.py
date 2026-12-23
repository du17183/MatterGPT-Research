from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.w=nn.Parameter(torch.full((2,1,1,8,1),.03))
 def pre(self,i,c):
  if i==4:
   pos=torch.arange(c.t,device=c.x.device) if c.full else c.slot
   angle=pos[:,None].float()*torch.exp(-torch.arange(32,device=c.x.device)*math.log(10000)/32)
   def rot(z):
    x=z.unflatten(-1,(8,32,2))
    a,b=x.unbind(-1);s=angle.sin()[:,None,:];co=angle.cos()[:,None,:]
    delta=(torch.stack([a*co-b*s,b*co+a*s],-1)-x).flatten(-2)
    return z+(self.w*delta).flatten(-2)
   c.q=rot(c.q);c.k=rot(c.k)

