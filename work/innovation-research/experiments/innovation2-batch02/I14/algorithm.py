from core import *
class Method(Plain):
 """Pareto line search of per-role trust regions. Training examples only."""
 @torch.no_grad()
 def optimize(self,origin,ds):
  t=ds['y'][:192];m=t>=0;x=ds['x'][:192][m][::13];y=t[m][::13]
  f=classes.to(x.device)
  initial=F.linear(x,origin)
  delta=self.w-origin;out=origin.clone();log=[]
  for r in range(4):
   def cost(a):
    w=out+a*(f==r)[:,None]*delta
    z=F.linear(x,w)
    kl=F.kl_div(z.log_softmax(-1),initial.softmax(-1),reduction='batchmean')
    loss=F.cross_entropy(z,y)+5*F.relu(kl-.002)
    log.append(dict(state=r,action=a,reward=-float(loss)));return float(loss)
   l,h=0.,1.
   for _ in range(3):
    p=(2*l+h)/3;q=(l+2*h)/3
    if cost(p)<cost(q):h=q
    else:l=p
   out.add_((h+l)/2*(f==r)[:,None]*delta)
  self.w.copy_(out);return log
