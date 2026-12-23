from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.a=nn.Linear(D,32);self.o=nn.Linear(32,N,bias=False);nn.init.zeros_(self.o.weight)
 def forward(self,x):
  u=self.a(x);z=u.sort(descending=True).values
  rank=torch.arange(1,33,device=x.device,dtype=x.dtype)
  s=z.cumsum(-1)-1
  k=((z*rank>s).long().sum(-1,keepdim=True)).clamp(1,32)
  th=s.gather(-1,k-1)/k
  return F.linear(x,self.w)+self.o((u-th).relu())
