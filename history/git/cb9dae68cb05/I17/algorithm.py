from risk import *
class Classifier(Risk):
 def __init__(self,d):
  super().__init__();self.w=nn.Parameter(torch.zeros(d));self.register_buffer('prob',torch.zeros(d))
 def forward(self,x):
  return x@self.w-3.5
 def loss(self,x,y):
  a=F.binary_cross_entropy_with_logits(self(x),y)
  high=self(x[y==1]);lo=self(x[y==0])
  return a+.08*F.softplus(lo[None]-high[:,None]).mean()
