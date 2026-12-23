from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.f=nn.Linear(D,48);self.pred=nn.Embedding(N,48);self.out=nn.Linear(48,D)
 def forward(self,x):return F.linear(x+.05*self.out(self.f(x).tanh()),self.w)
 def loss(self,x,y,r,z):
  with torch.no_grad():
   draw=torch.multinomial(z.detach().flatten(0,-2).softmax(-1),1).view_as(y)
   t=torch.where(torch.rand_like(y,dtype=torch.float)<.5,draw,y.clamp_min(0))
  score=(self.f(x).tanh()*self.pred(t)).sum(-1)/math.sqrt(48)
  aux=F.binary_cross_entropy_with_logits(score,(t!=y).float(),reduction='none')
  return average(ce(z,y)+.1*aux*(y>=0),y)

