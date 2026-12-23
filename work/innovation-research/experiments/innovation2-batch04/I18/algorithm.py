from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.map=nn.Linear(32,N,bias=False);nn.init.zeros_(self.map.weight)
 def forward(self,x):
  t=x.reshape(*x.shape[:-1],32,16)
  # differential entropy proxy of the channel-group spectrum via circular autocorrelation
  u=(t*t.roll(1,-1)).sum(-1)/(t.square().sum(-1)+1.e-5)
  return F.linear(x,self.w)+self.map(u)
