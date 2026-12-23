from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.norm=nn.LayerNorm(D);self.stem=nn.Linear(D,48);self.gate=nn.Linear(D,48);self.out=nn.Linear(48,N,bias=False);nn.init.zeros_(self.out.weight)
 def forward(self,x):
  y=self.norm(x);h=self.stem(y)
  for _ in range(3):h=h+.2*torch.sin(self.gate(y)+h)
  return F.linear(x,self.w)+self.out(h)
