from backbone import *
class Method(Adapter):
 def objective(self,l,c,y,m):
  z=m.head(m.ln_f(m.linear(torch.cat(c.h.unbind(),-1))))[:,1:]
  return l+.0002*torch.logsumexp(z[y>=0],dim=-1).square().mean()

