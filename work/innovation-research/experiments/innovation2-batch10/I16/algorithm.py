from backbone import *
class Method(History):
 def __init__(self):super().__init__();self.f=nn.Embedding(9,D)
 def post(self,i,c):
  if i==4:
   t=self.image[c.ids]
   def lag(k):return F.pad(t[:,:-k],(0,0,k,0))[:,:t.size(1)]
   v,w=lag(3),lag(6);r=t[:,:,:3]
   volume=(torch.linalg.cross(v[:,:,:3],w[:,:,:3])*r).sum(-1).long().clamp(-4,4)
   c.h=c.h+.014*self.f(self.now(volume+4,c))*self.now(t[:,:,3:]*v[:,:,3:]*w[:,:,3:],c)

