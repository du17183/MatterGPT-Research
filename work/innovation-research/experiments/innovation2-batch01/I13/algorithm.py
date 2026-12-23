from core import *
class Method(Plain):
 """Cross-entropy method over disjoint coordinate groups of an MLE update."""
 @torch.no_grad()
 def optimize(self,origin,ds):
  delta=self.w-origin
  t=ds['y'][:192];x=ds['x'][:192][t>=0][::13]; y=t[t>=0][::13]
  a=F.linear(x,origin);p=torch.full((16,),.5,device=x.device)
  log=[];best=(-math.inf,None)
  for k in range(6):
   acts=torch.bernoulli(p.expand(4,-1));results=[]
   for act in acts:
    w=origin+delta*act.repeat_interleave(32)
    value=-F.cross_entropy(F.linear(x,w),y)-.005*act.mean()
    results.append(value)
    if value.item()>best[0]:best=(value.item(),w)
    log.append(dict(state=p.tolist(),action=act.tolist(),reward=float(value)))
   p=.4*p+.6*acts[torch.stack(results).topk(2).indices].mean(0)
  self.w.copy_(best[1]);return log
