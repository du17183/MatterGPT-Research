from backbone import *
class Method(Adapter):
 def __init__(self):super().__init__();self.seed=nn.Parameter(torch.randn(6,1,D)*.013);self.recover=nn.Linear(D,6)
 def post(self,i,c):
  if i==3:
   super().post(i,c);j=(torch.arange(c.h.shape[1],device=c.h.device)+getattr(self,'offset',0))%6
   c.h=c.h+self.seed[j]
 def objective(self,l,c,y,m):
  h=c.hist[6].mean(0)[:,1:]
  w=(y>=0).float();phi=(h*w[...,None]).sum(1)/w.sum(-1,keepdim=True)
  return l+.025*F.cross_entropy(self.recover(phi),(torch.arange(y.size(0),device=y.device)+getattr(self,'offset',0))%6)

