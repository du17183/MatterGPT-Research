from backbone import *
class Method(History):
 def __init__(self):super().__init__();self.f=nn.Sequential(nn.Linear(4,24),nn.GELU(),nn.Linear(24,D))
 def post(self,i,c):
  if i==4:
   ids=self.index[c.ids];n=torch.arange(1,21,device=ids.device)
   cur=(ids[:,:,None]==n).float()
   left=F.pad(cur[:,:-1],(0,0,1,0))
   adj=self.prefix(left.unsqueeze(-1)*cur.unsqueeze(-2),c)
   a=adj+adj.transpose(-1,-2);q=self.now(cur,c)
   h=(q[:,:,None,:]@a).squeeze(-2)
   h2=(h[:,:,None,:]@a).squeeze(-2)
   out=torch.stack([h.amax(-1),(h2>0).float().sum(-1),(h2*q).sum(-1),(h2*h).sum(-1)],-1)
   c.h=c.h+.06*self.f(out.log1p())*q.sum(-1,keepdim=True)

