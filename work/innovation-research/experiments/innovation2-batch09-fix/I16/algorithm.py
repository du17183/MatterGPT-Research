from backbone import *
class Method(History):
 def __init__(self):
  super().__init__();self.axis=nn.Linear(3,D,bias=False)
 def post(self,i,c):
  if i==4:
   # Charge displacement from previous edges at the current endpoint.
   a=self.index[c.ids];x=self.image[c.ids];r=torch.arange(1,21,device=a.device)
   src=F.pad(a[:,:-2],(2,0))[:,:a.size(1)]
   dst=F.pad(a[:,:-1],(1,0))
   d=(src[:,:,None]==r).float()-(dst[:,:,None]==r).float()
   flux=self.prefix(d[...,None]*x[:,:,None,:3],c)
   j=self.now(a,c)
   net=(flux*(j[...,None,None]==r[:,None])).sum(-2)
   c.h=c.h+.045*self.axis(net.tanh())

