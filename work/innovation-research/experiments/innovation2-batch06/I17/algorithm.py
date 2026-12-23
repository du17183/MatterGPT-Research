from backbone import *
class Method(History):
 def __init__(self):super().__init__();self.emb=nn.Embedding(18,D)
 def post(self,i,c):
  if i==3:
   ids=self.index[c.ids];pos=torch.arange(ids.size(1),device=ids.device)
   here=pos if c.full else c.slot
   dt=here[:,None]-pos[None,:]
   x=self.now(ids,c)
   match=(x[:,:,None]==ids[:,None,:])&(dt>0)&(x[:,:,None]>0)
   dist=torch.where(match,dt,1000).amin(-1)
   code=torch.where(x>0,dist.clamp(max=17),0)
   c.h=c.h+.012*self.emb(code)

