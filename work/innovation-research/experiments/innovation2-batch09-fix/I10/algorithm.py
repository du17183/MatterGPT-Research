from backbone import *
class Method(Adapter):
 def __init__(self):
  super().__init__();self.link=nn.Linear(D,32)
 def objective(self,l,c,y,m):
  # Learn a metric tying completed edges with a common first endpoint even when their first endpoints are far apart.
  t=c.ids[:,1:]
  f=self.link(c.hist[4].mean(0)[:,1:])
  z=F.normalize(f,dim=-1)
  h=(classes.to(t.device)[t]==1)&(y>=0)
  src=F.pad(t[:,:-2],(2,0))
  v=h[:,:,None]&h[:,None,:]&~torch.eye(h.size(1),device=t.device,dtype=torch.bool)
  target=src[:,:,None]==src[:,None,:]
  return l+.03*F.binary_cross_entropy_with_logits((3*(z@z.transpose(-1,-2))-.8)[v],target[v].float())

