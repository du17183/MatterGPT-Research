from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w)
  self.register_buffer('bits',torch.randn(D,7))
  self.register_buffer('address',torch.zeros(128,N))
 def code(self,x):
  return ((x@self.bits>0).long()*2**torch.arange(7,device=x.device)).sum(-1)
 def prepare(self,d):
  m=d['y'][:192]>=0;x=d['x'][:192][m]
  bins=self.code(x);a=torch.bincount(bins*N+d['y'][:192][m],minlength=128*N).view(128,N).float()
  self.address.copy_(torch.log1p(a/(a.sum(1,keepdim=True)+1)))
 def forward(self,x):return super().forward(x)+.25*F.embedding(self.code(x),self.address)
