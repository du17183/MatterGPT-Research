from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.a=nn.Linear(D,8);self.b=nn.Linear(D,8);self.write=nn.Linear(81,2*D)
 def post(self,i,c):
  if i==4:
   p,q=normalize(c.h).unbind()
   a=F.pad(self.a(p),(0,1),value=1);b=F.pad(self.b(q),(0,1),value=1)
   h=self.write((a[...,None]*b[...,None,:]).flatten(-2))
   c.h=c.h+.09*h.unflatten(-1,(2,D)).movedim(-2,0)

