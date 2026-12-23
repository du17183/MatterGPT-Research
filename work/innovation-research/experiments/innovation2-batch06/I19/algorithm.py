from backbone import *
class Method(History):
 def __init__(self):
  super().__init__();self.f=nn.Linear(D,32);self.s=nn.Linear(D,32);self.rel=nn.Linear(3,32);self.write=nn.Linear(32,D,bias=False)
 def mid(self,i,c):
  if i==3:
   g=self.now(self.image[c.ids],c)
   y=self.f(c.lag(2)).tanh()*self.s(c.lag(1)).tanh()*self.rel(g[:,:,:3])
   c.att=c.att+.1*self.write(y)*g[:,:,3:]

