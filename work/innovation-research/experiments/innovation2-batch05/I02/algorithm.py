from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w)
  self.layers=nn.ModuleList(nn.Linear(32,96,bias=False) for _ in range(2))
 def forward(self,x):
  a=x.reshape(-1,4,4,32)
  for layer in self.layers:
   q,k,v=layer(a).chunk(3,-1)
   a=(a+.1*((q@k.transpose(-1,-2))/math.sqrt(32)).softmax(-1)@v).transpose(1,2)
  return F.linear(a.reshape_as(x),self.w)

