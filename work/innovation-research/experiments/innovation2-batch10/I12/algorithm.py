from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.clip=nn.Linear(D,8)
 def post(self,i,c):
  if i==4:
   r=c.delta.unflatten(-1,(8,64))
   bound=.05+.15*self.clip(normalize(c.hist[2])).sigmoid()[...,None]
   c.h=c.h+.085*(r.clamp(min=-bound,max=bound)-r).flatten(-2)

