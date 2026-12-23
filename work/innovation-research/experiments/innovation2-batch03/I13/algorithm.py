from core import *
class Method(Plain):
 @torch.no_grad()
 def optimize(self,origin,ds):
  # Greedy codebook selection for the signed residual using Lloyd iterations.
  v=self.w-origin;c=torch.linspace(float(v.min()),float(v.max()),9,device=v.device)
  log=[]
  for i in range(8):
   sel=(v[...,None]-c).abs().argmin(-1)
   m=torch.bincount(sel.flatten(),minlength=9)
   update=torch.zeros_like(c).scatter_add(0,sel.flatten(),v.flatten())/m.clamp_min(1)
   log.append(dict(state=c.tolist(),action=update.tolist(),reward=-float((v-update[sel]).square().mean())))
   c=update
  self.w.copy_(origin+c[sel]);return log
