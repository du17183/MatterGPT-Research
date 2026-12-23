from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.d=nn.Linear(D,16);self.u=nn.Linear(16,D)
 def post(self,i,c):
  if i==6:
   j=(torch.arange(c.h.shape[1],device=c.h.device)+getattr(self,'offset',0))%6
   h=torch.stack([normalize(q) for q in c.hist[1:7]],2)
   p=(torch.arange(6,device=j.device)==j[:,None])[None,:,:,None,None]
   c.h=c.h+.043*self.u(F.gelu(self.d((h*p).sum(2))))

