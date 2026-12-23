from backbone import *
class Method(Adapter):
 def objective(self,l,c,y,m):
  # Encourage layer 6 to point to the most recent mention of a repeated site.
  x=c.ids;i=torch.arange(x.size(1),device=x.device)
  idx=torch.tensor([int(itos.get(k,'').isdecimal()) for k in range(N+1)],device=x.device)
  same=(x[:,:,None]==x[:,None,:])&(i[:,None]>i[None,:])&idx[x].bool()[:,:,None]
  target=(same*i).amax(-1)
  logits=(c.keys[5][0, :,0]@c.keys[5][0,:,1].transpose(-1,-2))/8
  z=logits.masked_fill(i[:,None]<i[None,:],-1e4)
  return l+.008*F.cross_entropy(z[target>0],target[target>0])

