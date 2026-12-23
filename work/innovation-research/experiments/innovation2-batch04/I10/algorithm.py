from core import *
class Method(Plain):
 def loss(self,x,y,r,z):
  # local adversarial representation perturbation projected off hidden direction
  with torch.no_grad():
   dy=z.softmax(-1)-F.one_hot(y.clamp_min(0),N).float()
   direction=dy@self.w
   f=F.normalize(x,dim=-1);v=F.normalize(direction-(direction*f).sum(-1,keepdim=True)*f,dim=-1)
  zz=self(x+.03*v)
  return average(ce(z,y),y)+.08*average(ce(zz,y),y)
