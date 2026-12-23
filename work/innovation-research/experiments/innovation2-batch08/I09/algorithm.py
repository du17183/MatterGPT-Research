from backbone import *
class Method(Adapter):
 def __init__(self):
  super().__init__();self.match=nn.Linear(2*D,1)
 def objective(self,l,c,y,m):
  h=(c.hist[4][:,:,1:]*((y>=0)[None,:,:,None])).sum(2)/(y>=0).sum(-1)[None,:,None]
  a,b=h.unbind()
  good=self.match(torch.cat([a,b],-1));bad=self.match(torch.cat([a,b.roll(1,0)],-1))
  return l+.03*(F.softplus(-good)+F.softplus(bad)).mean()

