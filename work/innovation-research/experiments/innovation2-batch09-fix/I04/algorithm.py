from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.controller=nn.Linear(D,4*32)
 def ff(self,i,c):
  if i==3:
   a,b,d,e=self.controller(c.ff_in).unflatten(-1,(32,4)).tanh().unbind(-1)
   z=c.act.unflatten(-1,(32,64))
   r=torch.maximum((1+a[...,None])*z+.1*b[...,None],d[...,None]*z+.1*e[...,None])
   c.act=c.act+.025*(r-z).flatten(-2)

