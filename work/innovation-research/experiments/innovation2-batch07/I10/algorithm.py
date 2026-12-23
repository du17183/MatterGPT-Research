from backbone import *
class Method(Adapter):
 def objective(self,l,c,y,m):
  # Conditional InfoNCE across sequences. Prediction is training-only.
  a=F.normalize(c.hist[4].mean(0)[:,1:-3],dim=-1)
  t=F.normalize(c.hist[7].mean(0)[:,4:].detach(),dim=-1)
  score=torch.einsum('bld,cld->blc',a,t)/.13
  mask=y[:,3:]>=0
  lab=torch.arange(len(y),device=y.device)[:,None].expand_as(mask)
  return l+.05*F.cross_entropy(score[mask],lab[mask])

