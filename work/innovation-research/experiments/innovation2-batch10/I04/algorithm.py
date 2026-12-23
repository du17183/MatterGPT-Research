from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.r=nn.Parameter(torch.zeros(2,1,1,8,2))
 def mid(self,i,c):
  if i==3:
   mask=c.valid().to(c.x.dtype)
   if mask.ndim==1:mask=mask[None]
   mean=mask@unhead(c.values[i])/mask.sum(-1,keepdim=True).clamp_min(1)
   a,b=self.r.unbind(-1)
   c.att=c.att+(a[...,None]*c.v.unflatten(-1,(8,64))-b[...,None]*mean.unflatten(-1,(8,64))).flatten(-2)

