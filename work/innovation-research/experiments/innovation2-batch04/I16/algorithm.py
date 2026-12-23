from core import *
from risk import Risk
class Classifier(Risk):
 def __init__(self,d):
  super().__init__();self.t=nn.Linear(d,1);self.register_buffer('mu',torch.zeros(2,d));self.register_buffer('var',torch.ones(2,d))
 def forward(self,x):
  score=(((x[:,None]-self.mu)**2/self.var)+self.var.log()).sum(-1)
  return self.t(x).squeeze(-1)+(score[:,0]-score[:,1]).clamp(-20,20)*.05
 def loss(self,x,y):
  with torch.no_grad():
   for v in range(2):
    z=x[y==v];self.mu[v]=z.mean(0);self.var[v]=z.var(0)+.04
  return super().loss(x,y)
