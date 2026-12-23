from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.register_buffer('path',torch.zeros(N,N))
  self.alpha=nn.Parameter(torch.tensor(0.))
 def prepare(self,d):
  y=d['y'][:192];valid=(y[:,:-1]>=0)&(y[:,1:]>=0)
  counts=torch.bincount((y[:,:-1][valid]*N+y[:,1:][valid]),minlength=N*N).view(N,N).float()
  self.path.copy_(counts/(counts.sum(-1,keepdim=True)+1))
 def forward(self,x):
  z=super().forward(x)
  # Predict the continuation and back-project support of that continuation
  return z+torch.sigmoid(self.alpha)*((z.softmax(-1)@self.path)@self.path.T)
