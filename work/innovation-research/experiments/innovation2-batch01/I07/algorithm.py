from core import *
class Method(Plain):
 def loss(self,x,y,r,z):
  l=ce(z,y)
  per=l.sum(-1)/(y>=0).sum(-1).clamp_min(1)
  return .75*average(l,y)+.25*torch.topk(per,max(1,len(x)//4)).values.mean()
