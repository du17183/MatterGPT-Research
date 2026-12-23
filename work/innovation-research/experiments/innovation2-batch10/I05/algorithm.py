from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.bridge=nn.Parameter(torch.ones(2,1,1,D)*.005)
 def post(self,i,c):
  if i==3:
   post=normalize(c.h)*c.x.std(-1,keepdim=True,unbiased=False)+c.x.mean(-1,keepdim=True)
   c.h=c.h+self.bridge*(post-c.h)

