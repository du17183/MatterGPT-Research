from backbone import *
class Method(Adapter):
 def __init__(self):
  super().__init__();self.predict=nn.Linear(D,4)
 def objective(self,l,c,y,m):
  # Predict how long before the current endpoint next appears, right-censored.
  t=c.ids[:,1:];i=torch.arange(t.size(1),device=t.device)
  time=i[None]-i[:,None]
  match=(t[:,:,None]==y[:,None,:])&(time>=0)
  target=torch.where(match,time,1000).amin(2)
  mask=(classes.to(t.device)[t]==0)&(y>=0)
  w=(target[...,None]>=torch.tensor([3,9,1000],device=y.device)).sum(-1)
  return l+.02*F.cross_entropy(self.predict(c.hist[4].mean(0)[:,1:])[mask],w[mask])

