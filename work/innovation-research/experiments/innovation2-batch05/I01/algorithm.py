from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w)
  self.qkv=nn.Linear(64,3*4*12,bias=False)
  self.pre=nn.Parameter(torch.eye(4)); self.post=nn.Parameter(torch.eye(4))
  self.out=nn.Linear(48,64,bias=False)
 def forward(self,x):
  q,k,v=self.qkv(x.reshape(-1,8,64)).view(-1,8,3,4,12).permute(2,0,3,1,4).unbind()
  a=(q@k.transpose(-2,-1))/math.sqrt(12)
  a=((a.movedim(1,-1)@self.pre).softmax(-2)@self.post).movedim(-1,1)
  h=self.out((a@v).transpose(1,2).reshape(-1,8,48))
  return F.linear(x+.08*h.reshape_as(x),self.w)

