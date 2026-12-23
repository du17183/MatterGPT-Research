from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.bias=nn.Parameter(torch.zeros(4,3,2,1,1,D))
 def pre(self,i,c):
  if 1<=i<=4:
   q,v,_=self.bias[i-1].unbind();c.q=c.q+q;c.v=c.v+v
 def post(self,i,c):
  if 1<=i<=4:c.h=c.h+self.bias[i-1,2]

