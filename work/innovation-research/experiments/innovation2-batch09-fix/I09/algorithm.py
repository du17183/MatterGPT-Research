from backbone import *
class Method(Adapter):
 def __init__(self):super().__init__();self.read=nn.Linear(D,8)
 def objective(self,l,c,y,m):
  # Auxiliary segmented progress calibration based on fraction of edge declarations covered.
  mask=y>=0
  t=c.ids[:,1:]
  ends=(((classes.to(t.device)[t]==1)&mask).long()).cumsum(-1)
  frac=(8*ends//ends[:,-1:].clamp_min(1)).clamp_max(7)
  pred=self.read(c.hist[4].mean(0)[:,1:])
  return l+.02*F.cross_entropy(pred[mask],frac[mask])

