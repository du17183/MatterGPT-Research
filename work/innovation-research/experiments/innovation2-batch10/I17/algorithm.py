from backbone import *
class Method(History):
 def __init__(self):super().__init__();self.f=nn.Linear(2,D,bias=False)
 def post(self,i,c):
  if i==4:
   z=self.image[c.ids][:,:,3];x=self.index[c.ids];ids=torch.arange(1,21,device=x.device)
   a=F.pad(x[:,:-2],(2,0))[:,:x.size(1)];b=F.pad(x[:,:-1],(1,0))
   # Disjoint from the whole prior partial graph, or expanding it by one vertex?
   seen=(((a[...,None]==ids)|(b[...,None]==ids)).long()*z[...,None].long()).cumsum(1)
   old=F.pad(seen[:,:-1],(0,0,1,0))>0
   u=((a[...,None]==ids)&old).any(-1).long()+((b[...,None]==ids)&old).any(-1).long()
   w=torch.stack([(u==0)*z,(u==1)*z],-1)
   c.h=c.h+.04*self.f(self.prefix(w,c).log1p())

