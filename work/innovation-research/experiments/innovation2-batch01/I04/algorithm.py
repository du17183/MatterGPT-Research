from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w)
  self.centers=nn.Parameter(torch.randn(4,D)*.04)
  self.expert=nn.Linear(D,4*12)
  self.mix=nn.Linear(12,N,bias=False)
 def forward(self,x):
  e=self.expert(x).unflatten(-1,(4,12))
  a=F.linear(x,self.centers)
  # Two iterations of agreement routing per token
  for _ in range(2):
   s=(a.softmax(-1).unsqueeze(-1)*e).sum(-2)
   a=a+(F.normalize(s.unsqueeze(-2),dim=-1)*F.normalize(e,dim=-1)).sum(-1)
  return super().forward(x)+.1*self.mix(s)
