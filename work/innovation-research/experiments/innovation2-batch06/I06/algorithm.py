from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.f=nn.Sequential(nn.Linear(D,16),nn.SiLU(),nn.Linear(16,D*2))
 def post(self,i,c):
  if i==4:
   g,b=self.f(normalize(c.h).flip(0)).chunk(2,-1)
   c.h=c.h+.025*(g.tanh()*c.h+b)

