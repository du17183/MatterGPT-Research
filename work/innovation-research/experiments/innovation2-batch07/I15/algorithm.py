from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.proj=nn.Linear(D,32);self.cell=nn.GRUCell(32,32);self.out=nn.Linear(32,D)
 def post(self,i,c):
  if 1<=i<=5:
   z=self.proj(normalize(c.h)).flatten(0,2)
   c.state=self.cell(z,torch.zeros_like(z) if i==1 else c.state)
   if i==5:c.h=c.h+.085*self.out(c.state.reshape(*c.h.shape[:-1],32))

