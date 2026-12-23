from core import *
class Method(Plain):
 """Attention over learned exterior products of feature pairs."""
 def __init__(self,w):
  super().__init__(w);self.left=nn.Linear(D,48);self.right=nn.Linear(D,48)
  self.out=nn.Linear(15,N,bias=False)
 def forward(self,x):
  u,v=[f(x).unflatten(-1,(6,8)) for f in (self.left,self.right)]
  a=(u@v.transpose(-1,-2))/math.sqrt(8)
  a=(a-a.transpose(-1,-2)).softmax(-1)
  rel=torch.cat([a[...,i,i+1:]-a[...,i+1:,i] for i in range(5)],-1)
  return super().forward(x)+.2*self.out(rel)
