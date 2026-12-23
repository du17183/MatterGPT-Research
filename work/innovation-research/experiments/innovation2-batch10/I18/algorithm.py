from backbone import *
class Method(History):
 def __init__(self):super().__init__();self.g=nn.Embedding(4,D)
 def post(self,i,c):
  if i==3:
   # Longest earlier matching suffix, capped at three tokens.
   x=c.ids
   pos=torch.arange(x.size(1),device=x.device)
   def old(k):return F.pad(x[:,:-k],(k,0),value=N)[:,:x.size(1)] if k else x
   links=pos[None,:]<(pos[:,None] if c.full else c.slot)
   cnt=0
   for k in range(3):
    z=old(k);links=links&(self.now(z,c)[:,:,None]==z[:,None,:]);cnt=cnt+links.any(-1).long()
   c.h=c.h+.02*self.g(cnt)

