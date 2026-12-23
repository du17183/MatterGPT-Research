from core import *
class Method(Plain):
 """Forward pursuit in the singular basis of the adaptation, re-evaluate after each step."""
 @torch.no_grad()
 def optimize(self,origin,ds):
  u,s,v=torch.linalg.svd(self.w-origin,full_matrices=False)
  t=ds['y'][:192];x=ds['x'][:192][t>=0][::13];y=t[t>=0][::13]
  here=origin.clone();log=[];state=[]
  def score(w):
   z=F.linear(x,w)
   return -(F.cross_entropy(z,y)+.02*(z-F.linear(x,origin)).square().mean()).item()
  for k in range(4):
   now=score(here);best=(0.,None,None)
   for a in range(6):
    if a in state:continue
    alt=here+s[a]*u[:,a,None]*v[a]
    gain=score(alt)-now;log.append(dict(state=list(state),action=a,reward=gain))
    if gain>best[0]:best=(gain,a,alt)
   if best[1] is None:break
   state.append(best[1]);here=best[2]
  self.w.copy_(here);return log
