from core import *
from risk import Risk
class Classifier(Risk):
 def __init__(self,d):
  super().__init__();self.hazard=nn.Parameter(torch.full((d,),-4.))
 def forward(self,x):
  s=(x>0).float()@F.softplus(self.hazard)
  return s+torch.log(-torch.expm1(-s).clamp(max=-1e-8))

