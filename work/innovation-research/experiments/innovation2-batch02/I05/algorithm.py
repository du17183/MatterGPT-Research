from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.P=nn.Linear(D,24)
  self.register_buffer('knots',torch.linspace(-2,2,9))
  self.U=nn.Linear(216,N,bias=False)
 def forward(self,x):
  y=(1-2*(self.P(x).unsqueeze(-1)-self.knots).abs()).clamp_min(0)
  return super().forward(x)+.12*self.U(y.flatten(-2))
