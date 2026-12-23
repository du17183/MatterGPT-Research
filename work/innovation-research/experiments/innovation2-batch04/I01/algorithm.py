from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.qkv=nn.Linear(64,48);self.out=nn.Linear(128,N,bias=False);nn.init.zeros_(self.out.weight)
 def forward(self,x):
  q,k,v=self.qkv(x.unflatten(-1,(8,64))).chunk(3,-1)
  raw=(q@k.transpose(-2,-1))/4
  # positive and complementary negative attention, zero response for constant value rows
  return F.linear(x,self.w)+self.out(((raw.softmax(-1)-(-raw).softmax(-1))@v).flatten(-2))
