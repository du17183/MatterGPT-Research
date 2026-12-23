from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.bridge=nn.Parameter(torch.full((2,1,1,4,2,1),.025))
 def pre(self,i,c):
  if i==5:
   def pool(x):
    y=x.unflatten(-1,(4,2,64))
    return (y+self.bridge*(y.mean(-2,keepdim=True)-y)).flatten(-3)
   c.k=pool(c.k);c.v=pool(c.v)

