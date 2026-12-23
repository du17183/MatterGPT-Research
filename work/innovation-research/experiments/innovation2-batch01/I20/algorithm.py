from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w)
  ids=torch.arange(N)
  # Gray code plus parity checks from the bitwise dot product
  bits=(((ids^(ids>>1))[:,None]>>torch.arange(10))&1).float()
  mat=((torch.arange(1,32)[:,None]>>torch.arange(10))&1).float()
  self.register_buffer('book',torch.cat([bits,(bits@mat.T)%2],1)*2-1)
  self.channel=nn.Linear(D,self.book.shape[1])
 def forward(self,x):
  return super().forward(x)+.1*self.channel(x).tanh()@self.book.T/math.sqrt(self.book.shape[1])
 def loss(self,x,y,r,z):
  keep=y>=0
  return average(ce(z,y),y)+.2*F.binary_cross_entropy_with_logits(self.channel(x[keep]),(1+self.book[y[keep]])*.5)
