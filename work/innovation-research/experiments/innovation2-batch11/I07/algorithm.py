from backbone import *
class Method(Adapter):
 def __init__(self):super().__init__();self.code=nn.Parameter(torch.randn(6,1,24)*.15)
 def post(self,i,c):
  if i==3:
   lanes=(torch.arange(c.h.shape[1],device=c.h.device)+getattr(self,'offset',0))%6
   z=self.a(normalize(c.h));self.latent=z if self.training else None
   c.h=c.h+.04*self.b(F.gelu(z+self.code[lanes]))
 def objective(self,l,c,y,m):
  a=self.latent
  # Train all lane pairs on a shared context, not separate generated candidates.
  t=self.b(F.gelu(a[:,:,:1,None,:]+self.code[:,0]))
  den=(self.code[:,0,None]-self.code[:,0]).abs().mean(-1).detach().clamp_min(.05)
  u=(t.unsqueeze(-2)-t.unsqueeze(-3)).abs().mean(-1)
  return l-.005*(u/den).clamp_max(1).mean()

