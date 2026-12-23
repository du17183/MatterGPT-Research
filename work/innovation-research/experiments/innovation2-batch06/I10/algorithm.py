from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.f=nn.Sequential(nn.Linear(32,8),nn.SiLU(),nn.Linear(8,32))
 def ff(self,i,c):
  if i==3:
   a=c.act.unflatten(-1,(32,64))
   gate=self.f(a.abs().mean(-1)).tanh()
   c.act=(a*(1+.04*gate.unsqueeze(-1))).flatten(-2)

