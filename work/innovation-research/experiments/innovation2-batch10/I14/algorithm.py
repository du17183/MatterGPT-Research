from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.router=nn.Linear(2,4);self.scale=nn.Parameter(torch.full((D,),.02))
 def post(self,i,c):
  if i==5:
   a,b=normalize(c.hist[2]).unbind();x,y=normalize(c.h).unbind()
   # 2x2 feature-dependent bargaining: use the conservative common part of both towers.
   q=self.router(torch.stack([(a-b).abs(),(x-y).abs()],-1)).softmax(-1)
   h=(q*torch.stack([a,b,x,y],-1)).sum(-1)
   c.h=c.h+self.scale*(h-normalize(c.h))

