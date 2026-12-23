from core import *
class Method(Plain):
 def loss(self,x,y,r,z):
  # endpoint permutation cost soft minimum between direct and swapped edge labels
  mask=(r==1)&(y>=0)&(y.roll(-1,1)>=0)
  l=z.log_softmax(-1);d=y[mask];e=y.roll(-1,1)[mask];a=l[mask];b=l.roll(-1,1)[mask]
  ids=torch.arange(len(d),device=z.device)
  p=a[ids,d]+b[ids,e];q=a[ids,e]+b[ids,d]
  return average(ce(z,y),y)-.025*torch.logaddexp(p,q).mean()
