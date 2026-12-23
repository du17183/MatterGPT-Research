from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.anchor=nn.Parameter(torch.randn(3,1,D)*.024)
 def post(self,i,c):
  if i==2:
   j=(torch.arange(c.h.shape[1],device=c.h.device)+getattr(self,'offset',0))%6
   c.h=c.h+self.anchor[j//2]*(1-2*(j%2))[:,None,None]

