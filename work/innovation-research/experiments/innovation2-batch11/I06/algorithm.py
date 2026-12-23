from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.read=nn.Linear(D,8);self.up=nn.Linear(8,D,bias=False)
  self.register_buffer('noise',torch.randn(6,1,8))
  self.logscale=nn.Parameter(torch.full((8,),-2.))
 def post(self,i,c):
  if i==3:
   j=(torch.arange(c.h.shape[1],device=c.h.device)+getattr(self,'offset',0))%6
   z=self.read(normalize(c.h));s=self.logscale.exp()
   c.h=c.h+.04*self.up(z+self.noise[j]*s)
 def objective(self,l,c,y,m):
  return l+.0004*((2*self.logscale).exp()-1-2*self.logscale).mean()

