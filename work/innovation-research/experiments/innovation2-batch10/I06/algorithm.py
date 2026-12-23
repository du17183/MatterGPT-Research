from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.left=nn.Linear(D,16,bias=False);self.right=nn.Linear(16,D*2,bias=False)
  nn.init.zeros_(self.right.weight)
 def pre(self,i,c):
  if i==3:
   # The two updates are algebraically tied, including opposite signs.
   w=self.right(self.left(normalize(c.x)))
   a,b=w.chunk(2,-1)
   c.q=c.q+a;c.k=c.k+b;c.v=c.v-a-b

