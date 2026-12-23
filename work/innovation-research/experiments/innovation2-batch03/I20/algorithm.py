from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.M=nn.Linear(D,32);self.scale=nn.Parameter(torch.tensor(.02));self.Y=nn.Parameter(torch.randn(N,32)*.05)
 def forward(self,x):
  u=.7*F.normalize(self.M(x),dim=-1);v=self.Y/(1+self.Y.norm(dim=-1,keepdim=True))
  dist=(u.square().sum(-1,keepdim=True)+v.square().sum(-1)-2*u@v.T).clamp_min(1e-5)
  d=torch.acosh(1.+2*dist/((1-u.square().sum(-1,keepdim=True))*(1-v.square().sum(-1))))
  return super().forward(x)-self.scale*d
