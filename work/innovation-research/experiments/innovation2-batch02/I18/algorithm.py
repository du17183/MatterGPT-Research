from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.register_buffer('associative',torch.zeros_like(w))
 def prepare(self,d):
  m=d['y'][:192]>=0
  x=d['x'][:192][m];y=d['y'][:192][m];q=F.one_hot(y,N).float()
  cov=x.T@x+120*torch.eye(D,device=x.device)
  self.associative.copy_(torch.linalg.solve(cov,x.T@q).T)
 def forward(self,x):return F.linear(x,self.w+.12*self.associative)
