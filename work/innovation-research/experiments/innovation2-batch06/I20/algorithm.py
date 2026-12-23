from backbone import *
class Method(History):
 def __init__(self):
  super().__init__();self.f=nn.Sequential(nn.Linear(8,16),nn.Tanh(),nn.Linear(16,D))
 def post(self,i,c):
  if i==4:
   ids=self.index[c.ids]
   first=F.pad(ids[:,:-2],(2,0))[:,:ids.size(1)]
   second=F.pad(ids[:,:-1],(1,0))
   g=self.image[c.ids];q=self.now(ids,c).unsqueeze(-1)
   def reduce(a,sign):
    w=((q==a[:,None,:])&(q>0)&c.valid()).float()
    return (w@g)*sign
   s=reduce(first,1);t=reduce(second,-1)
   c.h=c.h+.035*self.f(torch.cat((s+t,s-t),-1).asinh())

