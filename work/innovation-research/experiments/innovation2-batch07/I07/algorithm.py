from backbone import *
class Method(Adapter):
 def post(self,i,c):
  if self.training and i==2:
   keep=(torch.rand(1,c.h.size(1),1,1,device=c.h.device)>.18).float()
   c.h=c.x+(c.h-c.x)*keep/.82
  super().post(i,c)

