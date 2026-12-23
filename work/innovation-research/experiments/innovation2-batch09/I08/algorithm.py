from backbone import *
class Method(Adapter):
 def __init__(self):
  super().__init__();self.change=nn.Linear(D,1)
 def objective(self,l,c,y,m):
  # First use of an unseen translation, conditioned on the existing prefix.
  t=c.ids[:,1:];i=torch.arange(t.size(1),device=t.device)
  seen=((y[:,:,None]==t[:,None,:])&(i[None]<=i[:,None])).any(-1)
  mask=(classes.to(t.device)[y.clamp_min(0)]==1)&(y>=0)
  pred=self.change(c.hist[4].mean(0)[:,1:]).squeeze(-1)
  return l+.035*F.binary_cross_entropy_with_logits(pred[mask],(~seen)[mask].float())

