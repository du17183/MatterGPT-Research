from backbone import *
class Method(History):
 def __init__(self):
  super().__init__();self.f=nn.Embedding(5,D)
 def post(self,i,c):
  if i==4:
   # Run automaton of repeated row starts after each completed edge.
   x=self.image[c.ids][:,:,3];s=self.index[c.ids]
   a=F.pad(s[:,:-2],(2,0))[:,:s.size(1)]*x.long()
   def lag(t,k):return F.pad(t[:,:-k],(k,0))[:,:s.size(1)]
   z=torch.stack([(lag(a,k)==a) for k in [3,6,9,12]],-1).long().cumprod(-1).sum(-1)
   c.h=c.h+.015*self.f(self.now(z,c))*self.now(x,c)[...,None]

