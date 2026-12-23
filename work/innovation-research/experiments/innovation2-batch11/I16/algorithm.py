from backbone import *
class Method(History):
 def __init__(self):
  super().__init__();self.route=nn.Embedding(6,D)
 def post(self,i,c):
  if i==3:
   # Each lane carries one cyclic edge phase clock.
   e=self.prefix(self.image[c.ids][:,:,3].long(),c)
   j=(torch.arange(c.h.shape[1],device=c.h.device)+getattr(self,'offset',0))%6
   c.h=c.h+.025*self.route((e+j[:,None])%6)

