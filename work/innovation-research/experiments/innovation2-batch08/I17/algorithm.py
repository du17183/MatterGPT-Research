from backbone import *
class Method(History):
 def __init__(self):super().__init__();self.f=nn.Embedding(9,D)
 def post(self,i,c):
  if i==5:
   e=self.index[c.ids];t=self.image[c.ids][:,:,3].bool()
   a=F.pad(e[:,:-2],(2,0))[:,:e.size(1)]
   b=F.pad(e[:,:-1],(1,0))
   r=self.prefix(((a==b)&t).long(),c)
   c.h=c.h+.024*self.f(r.clamp_max(8))*self.now(t,c).unsqueeze(-1)

