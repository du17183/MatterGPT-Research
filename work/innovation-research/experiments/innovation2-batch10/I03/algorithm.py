from backbone import *
class Method(Adapter):
 def post(self,i,c):
  if 1<=i<=5:c.h=c.h+.015*self.b(F.gelu(self.a(normalize(c.h))))

