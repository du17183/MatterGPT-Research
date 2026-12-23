from core import *
class Method(Plain):
 def loss(self,x,y,r,z):
  l=ce(z,y);ok=(y>=0)
  # likelihood of a whole edge, group by first endpoint, partial initial edge retained
  group=(r==1).long().cumsum(-1)
  v=torch.zeros_like(l).scatter_add(1,group,l)
  n=torch.zeros_like(l).scatter_add(1,group,ok.float())
  hard=F.softplus(v/n.clamp_min(1)-2)
  return average(l,y)+.2*hard[n>0].mean()
