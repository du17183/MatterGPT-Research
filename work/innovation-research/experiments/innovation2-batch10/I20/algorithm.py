from backbone import *
class Method(History):
 def __init__(self):super().__init__();self.f=nn.Linear(6,D,bias=False)
 def post(self,i,c):
  if i==5:
   # Signed axis reversal frequency, skipping zero shifts.
   x=self.image[c.ids][:,:,:3]
   y=x.sign();n=self.prefix(y.abs(),c)
   before=(x!=0)*torch.arange(x.size(1),device=x.device)[None,:,None]
   prev=F.pad(before.cummax(1).values[:,:-1],(0,0,1,0))
   flips=self.prefix((y*y.gather(1,prev)<0).float(),c)
   c.h=c.h+.038*self.f(torch.cat([flips/n.clamp_min(1),1/(1+n)],-1))

