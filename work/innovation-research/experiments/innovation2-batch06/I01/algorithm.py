from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.probe=nn.Parameter(torch.randn(2,1,1,1,D)*.04)
 def post(self,i,c):
  if i==5:
   v=torch.stack(c.hist[1:],3)
   p=(normalize(v)*self.probe).sum(-1,keepdim=True).softmax(3)
   c.h=c.h+.035*((v*p).sum(3)-c.h)

