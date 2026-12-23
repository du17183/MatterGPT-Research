from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.hyper=nn.Linear(D,64);self.u=nn.Linear(D,8);self.v=nn.Linear(8,D)
 def post(self,i,c):
  if i==5:
   w=self.hyper(normalize(c.hist[1])).unflatten(-1,(8,8)).tanh()
   x=self.u(normalize(c.h)).unsqueeze(-2)
   c.h=c.h+.021*self.v((x@w).squeeze(-2))

