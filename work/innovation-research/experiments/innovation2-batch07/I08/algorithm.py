from backbone import *
class Method(Adapter):
 def start(self,x):
  if not self.training:return x
  return x+torch.empty_like(x).uniform_(-1,1)*(5/math.sqrt(D*x.size(2)))

