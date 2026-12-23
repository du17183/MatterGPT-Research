from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.g=nn.Linear(2*D,32);self.u=nn.Linear(D,32);self.v=nn.Linear(D,32);self.out=nn.Linear(32,D)
 def post(self,i,c):
  if i==3:
   a,b=normalize(c.h).unbind()
   gate=self.g(torch.cat([a,b],-1)).sigmoid()
   common=gate*self.u(a).tanh()+(1-gate)*self.v(b).tanh()
   c.h=c.h+.09*self.out(common)

