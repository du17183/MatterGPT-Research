from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.g=nn.Linear(D,D)
 def post(self,i,c):
  if i==5:
   g=(self.g(normalize(c.x))-4).sigmoid()
   # Carry the shallow state around the intervening blocks.
   c.h=c.h+g*(c.hist[2]-c.h)

