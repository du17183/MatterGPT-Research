from risk import *
class Classifier(Risk):
 def __init__(self,d):
  super().__init__();self.embed=nn.Linear(d,24)
  self.centers=nn.Parameter(torch.randn(4,24)*.2)
  self.c=nn.Linear(4,1)
 def forward(self,x):
  dist=(self.embed(x)[:,None]-self.centers).square().sum(-1)
  return self.c(torch.exp(-dist)).flatten()-3.5
