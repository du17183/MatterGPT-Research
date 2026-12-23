from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.down=nn.Linear(D,32);self.up=nn.Linear(32,N)
 def forward(self,x):
  h=self.down(x)
  # Signed, k-winner competition.
  cut=h.abs().topk(5).values[...,4:5]
  return super().forward(x)+.08*self.up(torch.where(h.abs()>=cut,h,0.))
