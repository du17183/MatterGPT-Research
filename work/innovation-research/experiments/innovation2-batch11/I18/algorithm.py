from backbone import *
class Method(History):
 def __init__(self):
  super().__init__();self.f=nn.Embedding(4,D)
 def post(self,i,c):
  if i==4:
   # Lane-specific logarithmic time horizon on the hidden value history.
   j=(torch.arange(c.h.shape[1],device=c.h.device)+getattr(self,'offset',0))%6
   vals=torch.stack([c.lag(x) for x in [1,2,4,8,16,32]],-2)
   pos=(torch.arange(6,device=j.device)==j[:,None])[None,:,None,:,None]
   val=(vals*pos).sum(-2)
   role=self.now(self.image[c.ids][:,:,3].long()+2*(self.index[c.ids]>0).long(),c)
   c.h=c.h+.025*self.f(role)*normalize(val)

