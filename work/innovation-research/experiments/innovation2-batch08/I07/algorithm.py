from backbone import *
class Method(Adapter):
 def __init__(self):
  super().__init__();self.map=nn.Linear(D,24)
 def objective(self,l,c,y,m):
  mask=y>=0
  a,b=self.map(c.hist[4][:,:,1:]).unbind()
  def st(z):
   h=z[mask];return (h-h.mean(0))/h.std(0,unbiased=False).clamp_min(1e-4)
  z=st(a).T@st(b)/mask.sum()
  ident=torch.eye(24,device=y.device)
  return l+.01*((z-ident).square()*(ident+.01)).sum()/24

