from backbone import *
class Method(History):
 def __init__(self):super().__init__();self.f=nn.Sequential(nn.Linear(6,24),nn.SiLU(),nn.Linear(24,D))
 def post(self,i,c):
  if i==4:
   v=self.image[c.ids];u=F.pad(v[:,:-3],(0,0,3,0))[:,:v.size(1)]
   x=self.now(v,c);y=self.now(u,c)
   a=x[:,:,:3];b=y[:,:,:3]
   z=torch.cat([torch.linalg.cross(a,b), (a*b).sum(-1,keepdim=True),a.square().sum(-1,keepdim=True),b.square().sum(-1,keepdim=True)],-1)
   c.h=c.h+.12*self.f(z)*x[:,:,3:]*y[:,:,3:]

