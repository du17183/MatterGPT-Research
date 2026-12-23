from backbone import *
class Method(Adapter):
 def objective(self,l,c,y,m):
  # Capture the early-late train gap, not the mean over all positions.
  z=m.head(m.ln_f(m.linear(torch.cat(c.h.unbind(),-1))))[:,1:]
  e=ce(z,y);t=(y>=0).float()
  early=t*(2*t.cumsum(-1)<=t.sum(-1,keepdim=True))
  def avg(k):return (e*k).sum(-1)/k.sum(-1).clamp_min(1)
  return l+.09*F.relu(avg(t-early)-avg(early).detach()).mean()

