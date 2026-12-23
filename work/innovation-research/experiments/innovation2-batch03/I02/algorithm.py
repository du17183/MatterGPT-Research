from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.f=nn.Linear(D,16);self.v=nn.Linear(64,64,bias=False)
 def forward(self,x):
  a,b=self.f(x).chunk(2,-1)
  q=F.softplus(a);k=F.softplus(b)
  kernel=1/(1+q.unsqueeze(-1)+k.unsqueeze(-2))
  p=kernel/kernel.sum(-1,keepdim=True)
  return super().forward(x+.1*self.v(p@x.unflatten(-1,(8,64))).flatten(-2))
