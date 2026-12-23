from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w)
  self.enc=nn.Linear(D,32);self.sign=nn.Parameter(torch.randn(32,32)*.03)
  self.gate=nn.Linear(32,32);self.mask=nn.Parameter(torch.zeros(32,32));self.proj=nn.Linear(32,D)
 def forward(self,x):
  h=self.enc(x);W=self.sign.tanh()*self.mask.sigmoid();g=self.gate(h).sigmoid()
  mul=((h.abs()+.01).log()@W).clamp(-3,3).exp()
  return F.linear(x+.05*self.proj(g*(h@W)+(1-g)*mul),self.w)

