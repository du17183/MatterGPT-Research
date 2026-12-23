from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.k=nn.Parameter(torch.randn(32,D)*.04);self.v=nn.Parameter(torch.randn(32,N)*.04)
 def forward(self,x):
  u=F.linear(x,self.k)
  a=F.softmax(u,dim=-1)
  # Hopfield retrieval until the second update
  b=F.softmax(u+(a@self.k)@self.k.T,dim=-1)
  return super().forward(x)+b@self.v
