from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.a=nn.Linear(N,16)
 def loss(self,x,y,r,z):
  m=(r==3)&(y>=0)&(ce(z,y).roll(2,1).detach()>.1)
  # hidden state of edge completion as teacher, logit features before its endpoints as student
  v=x[m].reshape(-1,16,32).mean(-1).detach()
  q=self.a(z.roll(2,1)[m])
  return average(ce(z,y),y)+.02*(1-F.cosine_similarity(q,v)).sum()/(y>=0).sum()
