from backbone import *
class Method(History):
 def __init__(self):super().__init__();self.read=nn.Sequential(nn.Linear(5,32),nn.GELU(),nn.Linear(32,D))
 def post(self,i,c):
  if i==3:
   ids=self.index[c.ids];a=torch.arange(1,65,device=ids.device)
   counts=self.prefix((ids.unsqueeze(-1)==a).float(),c)
   z=torch.stack([(counts>0).float().sum(-1),(counts==1).float().sum(-1),(counts==2).float().sum(-1),
      (counts>2).float().sum(-1),counts.amax(-1)],-1)
   c.h=c.h+.035*self.read(z.log1p())

