from core import *
class Method(Plain):
 def loss(self,x,y,r,z):
  sel=y>=0;q=z[sel];a=y[sel]
  pos=q.gather(-1,a[:,None]);neg=q.scatter(-1,a[:,None],-1e5).topk(3).values
  return average(ce(z,y),y)+.12*F.softplus(.2+neg-pos).mean()
