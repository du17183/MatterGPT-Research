from backbone import *
class Method(Adapter):
 def __init__(self):super().__init__();self.bias=nn.Parameter(torch.randn(6,24)*.05)
 def post(self,i,c):
  if i==3:
   j=(torch.arange(c.h.shape[1],device=c.h.device)+getattr(self,'offset',0))%6
   x=self.a(normalize(c.h));self.state=x if self.training else None
   c.h=c.h+.04*self.b(F.gelu(x+self.bias[j,None]))
 def objective(self,l,c,y,m):
  # Counterfactual average of all six internal interventions should recover plain features.
  x=self.state
  a=self.b(F.gelu(x.unsqueeze(-2)+self.bias).mean(-2))
  b=self.b(F.gelu(x)).detach()
  return l+.2*(a-b).square().mean()

