from backbone import *
class Method(History):
 def __init__(self):super().__init__();self.g=nn.Embedding(5,D)
 def post(self,i,c):
  if i==3:
   # Prefix proportion of completed edges joining the same species.
   x=self.image[c.ids][:,:,3];e=self.index[c.ids]
   a=F.pad(e[:,:-2],(2,0))[:,:e.size(1)]
   b=F.pad(e[:,:-1],(1,0))
   # Aggregate translations strictly by unordered type equality of endpoint atoms.
   bank=F.pad(c.ids,(0,22),value=N)
   src=bank.gather(1,a+1);dst=bank.gather(1,b+1)
   counts=self.prefix((x.bool()&(src==dst)).long(),c)
   z=(4*counts//self.prefix(x.long(),c).clamp_min(1)).clamp_max(4)
   c.h=c.h+.021*self.g(z)*self.now(x,c)[...,None]

