from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.conv=nn.Conv1d(8,8,5,padding=2,groups=8);self.s=nn.Linear(16,N,bias=False);nn.init.zeros_(self.s.weight)
 def forward(self,x):
  q=self.conv(x.reshape(-1,8,64))
  u=torch.cat([q.amax(-1),q.mean(-1)],-1).reshape(*x.shape[:-1],16)
  return F.linear(x,self.w)+self.s(u)
