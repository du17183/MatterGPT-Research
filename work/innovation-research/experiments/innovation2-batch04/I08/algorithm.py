from core import *
class Method(Plain):
 def loss(self,x,y,r,z):
  m=y>=0;lp=z.log_softmax(-1)
  confidence=lp.exp().amax(-1)
  actual=(lp.argmax(-1)==y).float()
  g=torch.arange(1,4,device=z.device)
  t=((r[...,None]==g)&m[...,None]).float()
  gap=((confidence-actual)[...,None]*t).sum((0,1))/t.sum((0,1)).clamp_min(1)
  return average(ce(z,y),y)+.1*gap.square().mean()
