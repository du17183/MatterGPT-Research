from core import *
from risk import Risk
class Classifier(Risk):
 def __init__(self,d):
  super().__init__();self.m=nn.Sequential(nn.Linear(d,20),nn.SiLU(),nn.Linear(20,1))
 def forward(self,x):return self.m(x).squeeze(-1)
 def loss(self,x,y):
  t=x.detach().requires_grad_();z=self(t)
  g=torch.autograd.grad(z.sum(),t,create_graph=True)[0]
  return F.binary_cross_entropy_with_logits(z,y)+.025*g.square().sum(-1).mean()
