from core import *
from risk import Risk
class Classifier(Risk):
 def __init__(self,d):
  super().__init__();self.scale=nn.Parameter(torch.randn(d,6));self.bias=nn.Parameter(torch.randn(d,6))
  self.out=nn.Parameter(torch.randn(d,6)*.02);self.base=nn.Parameter(torch.tensor(-2.))
 def forward(self,x):
  a=(x[...,None]*self.scale+self.bias).tanh()-self.bias.tanh()
  return (a*self.out).sum((-1,-2))+self.base

