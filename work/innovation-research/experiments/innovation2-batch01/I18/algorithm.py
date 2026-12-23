from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w)
  self.register_buffer('centers',torch.zeros(48,D))
  self.register_buffer('resid',torch.zeros(48,N))
 def prepare(self,data):
  x,y=data['x'][:192],data['y'][:192];t=y[y>=0];h=x[y>=0]
  u=F.normalize(h,dim=-1);c=u[::max(1,len(u)//48)][:48]
  for _ in range(4):
   a=F.one_hot((u@c.T).argmax(-1),48).float()
   c=F.normalize(a.T@u,dim=-1)
  self.centers.copy_(c)
  q=F.one_hot(t,N).float()-F.linear(h,self.w).softmax(-1)
  self.resid.copy_(a.T@q/(a.sum(0)[:,None]+10))
 def forward(self,x):
  a=(F.normalize(x,dim=-1)@self.centers.T*20).softmax(-1)
  return super().forward(x)+2*a@self.resid
