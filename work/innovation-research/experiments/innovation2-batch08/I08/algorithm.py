from backbone import *
class Method(Adapter):
 def __init__(self):
  super().__init__();self.score=nn.Linear(D,1)
 def objective(self,l,c,y,m):
  t=m.head(m.ln_f(m.linear(torch.cat(c.h.detach().unbind(),-1))))[:,1:]
  target=ce(t,y).detach().log1p();pred=self.score(c.hist[4].mean(0)[:,1:]).squeeze(-1)
  return l+.035*F.smooth_l1_loss(pred[y>=0],target[y>=0])

