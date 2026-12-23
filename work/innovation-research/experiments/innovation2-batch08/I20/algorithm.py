from backbone import *
class Method(History):
 def __init__(self):
  super().__init__();self.f=nn.Linear(8,D,bias=False)
  self.register_buffer('lanes',torch.tensor([[(-1.)**((x&y).bit_count()) for x in range(8)] for y in range(8)]))
 def post(self,i,c):
  if i==4:
   x=self.image[c.ids]
   index=x[:,:,0].abs().long()*4+x[:,:,1].abs().long()*2+x[:,:,2].abs().long()
   z=self.prefix(self.lanes[index]*x[:,:,3:],c)
   n=self.prefix(x[:,:,3:],c)
   # Walsh characters obtaining both even and odd parity support in the prefix.
   varied=(z.abs()<n).float()
   c.h=c.h+.12*self.f(varied)

