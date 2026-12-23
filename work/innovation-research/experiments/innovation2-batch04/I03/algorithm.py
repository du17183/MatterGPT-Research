from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);del self.w;self.register_buffer("w",w.clone())
  self.a=nn.Parameter(w.new_zeros(8,D));self.b=nn.Parameter(w.new_zeros(N,8));self.register_buffer('offset',torch.zeros_like(w))
 def prepare(self,data):
  y=data['y'][:8];x=data['x'][:8][y>=0];y=y[y>=0]
  grad=(F.linear(x,self.w).softmax(-1)-F.one_hot(y,N)).T@x/len(y)
  u,s,v=torch.linalg.svd(grad,full_matrices=False)
  self.a.copy_(v[:8]);self.b.copy_(u[:,8:16]);self.offset.copy_(self.b@self.a)
 def forward(self,x):return F.linear(x,self.w+(self.b@self.a-self.offset)*.25)
