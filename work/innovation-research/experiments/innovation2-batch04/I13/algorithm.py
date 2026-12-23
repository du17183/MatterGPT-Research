from core import *
class Method(Plain):
 def optimize(self,origin,ds):
  # one-dimensional exact convex line search on training likelihood
  x=ds['x'][:32];y=ds['y'][:32];m=y>=0;x=x[m];y=y[m]
  base=F.linear(x,origin);d=F.linear(x,self.w-origin);state=[0.,2.];log=[]
  with torch.no_grad():
   for i in range(12):
    a=sum(state)/2;z=base+a*d;s=float(((z.softmax(-1)*d).sum(-1)-d.gather(-1,y[:,None])[:,0]).mean())
    log.append(dict(state=state.copy(),action=a,reward=-F.cross_entropy(z,y).item(),slope=s));state[int(s>=0)]=a
   self.w.copy_(origin+a*(self.w-origin))
  return log
