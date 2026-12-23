from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.rate=nn.Parameter(torch.full((2,1,1,8,1),.06))
 def post(self,i,c):
  if i==4:
   h=c.h.unflatten(-1,(8,64));s=h.std(-1,keepdim=True,unbiased=False).clamp_min(1e-5)
   delta=h-h.mean(-1,keepdim=True)
   c.h=(h+self.rate*delta*(s.flip(0)/s-1)).flatten(-2)

