from backbone import *
class Method(Adapter):
 def objective(self,l,c,y,m):
  # Geometric separation only between nonidentical labels at the same relative grammar phase.
  z=F.normalize(c.hist[4].mean(0)[:,1:],dim=-1)
  t=torch.arange(y.size(1),device=y.device)
  v=(y[:,:,None]!=y[:,None,:])&(y>=0)[:,:,None]&(y>=0)[:,None,:]&((t[:,None]-t[None])%3==0)
  return l+.1*F.relu((z@z.transpose(-1,-2))[v]-.45).mean()

