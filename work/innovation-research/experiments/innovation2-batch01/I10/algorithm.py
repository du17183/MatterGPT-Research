from core import *
class Method(Plain):
 def loss(self,x,y,r,z):
  # Contrast two independently thinned mixtures within the same grammatical role
  i=(r==3).nonzero()[::3][:128]
  t=x[i[:,0],i[:,1]]
  def view():
   return F.normalize(F.linear(F.dropout(t,p=.15),self.w),dim=-1)
  sim=view()@view().T/.08
  return average(ce(z,y),y)+.12*F.cross_entropy(sim,torch.arange(len(t),device=t.device))
