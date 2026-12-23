from core import *
class Method(Plain):
 def loss(self,x,y,r,z):
  loss=average(ce(z,y),y)
  aux=[]
  for i in [1,2,3]:
   h=x[r==i];a=y[r==i];u=F.linear(.65*h+.35*h.roll(1,0),self.w)
   aux.append(.65*F.cross_entropy(u,a)+.35*F.cross_entropy(u,a.roll(1,0)))
  return loss+.12*torch.stack(aux).mean()
