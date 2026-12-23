from backbone import *
class Method(History):
 def __init__(self):super().__init__();self.f=nn.Embedding(10,D)
 def post(self,i,c):
  if i==4:
   ids=self.index[c.ids];a=F.pad(ids[:,:-1],(1,0))
   code=torch.minimum(a,ids)*32+torch.maximum(a,ids)
   on=(a>0)&(ids>0)
   q=self.now(code,c)
   hits=((q[:,:,None]==code[:,None,:])&on[:,None,:]&c.valid()).sum(-1)
   c.h=c.h+.025*self.f(hits.clamp_max(9))*self.now(on,c)[:,:,None]

