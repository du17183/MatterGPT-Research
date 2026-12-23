from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.f=nn.Sequential(nn.Linear(D,64),nn.LayerNorm(64),nn.GELU())
  self.pred=nn.Sequential(nn.Linear(64,24),nn.GELU(),nn.Linear(24,64));self.out=nn.Linear(64,D)
 def forward(self,x):return F.linear(x+.04*self.out(self.f(x)),self.w)
 def loss(self,x,y,r,z):
  a,b=[self.f(F.dropout(x,.18,True)) for _ in range(2)]
  def sim(h,k):return F.cosine_similarity(self.pred(h),k.detach(),dim=-1)
  return average(ce(z,y)+.025*(2-sim(a,b)-sim(b,a))*(y>=0),y)

