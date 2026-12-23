from backbone import *
class Method(Adapter):
 def __init__(self):super().__init__();self.scale=nn.Parameter(torch.ones(6,24)*.97+torch.randn(6,24)*.1)
 def post(self,i,c):
  if i==3:
   j=(torch.arange(c.h.shape[1],device=c.h.device)+getattr(self,'offset',0))%6
   c.h=c.h+.04*self.b(F.gelu(self.a(normalize(c.h)))*self.scale[j,None])
 def objective(self,l,c,y,m):
  v=self.b(self.scale-self.scale.mean(0));gram=v@v.T/D
  return l-.0003*torch.linalg.slogdet(gram+.001*torch.eye(6,device=v.device))[1]

