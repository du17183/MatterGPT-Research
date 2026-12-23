from backbone import *
class Method(History):
 def __init__(self):super().__init__();self.f=nn.Sequential(nn.Linear(3,16),nn.SiLU(),nn.Linear(16,D))
 def post(self,i,c):
  if i==3:
   v=self.image[c.ids][:,:,:3];g=self.prefix(v[:,:,:,None]*v[:,:,None,:],c)
   a,b,d=g[...,0,:].unbind(-1);_,e,f=g[...,1,:].unbind(-1);j=g[...,2,2]
   tr=a+e+j;minor=a*e+a*j+e*j-b*b-d*d-f*f
   det=a*e*j+2*b*d*f-e*d*d-j*b*b-a*f*f
   z=torch.stack([tr,minor,det],-1).clamp_min(0).log1p()
   c.h=c.h+.053*self.f(z)

