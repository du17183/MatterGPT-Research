from backbone import *
class Method(History):
 def __init__(self):super().__init__();self.f=nn.Embedding(16,D)
 def post(self,i,c):
  if i==3:
   ids=self.index[c.ids];prev=F.pad(ids[:,:-1],(1,0))
   gaps=(prev-ids).sign()*(prev-ids).abs().clamp(max=7)
   val=self.now(torch.where((ids>0)&(prev>0),gaps+8,0),c)
   c.h=c.h+.024*self.f(val)*(val>0).unsqueeze(-1)

