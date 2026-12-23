from backbone import *
class Method(History):
 def __init__(self):super().__init__();self.x=nn.Linear(6,D,bias=False)
 def post(self,i,c):
  if i==4:
   # Index sequence inversion density and lexicographic tie statistics
   a=self.index[c.ids];im=self.image[c.ids][:,:,3].bool()
   b=F.pad(a[:,:-1],(1,0));d=F.pad(a[:,:-2],(2,0))[:,:a.size(1)]
   prior=F.pad(a[:,:-4],(4,0))[:,:a.size(1)]
   # previous row source/target are at offsets 5 and 4
   past=F.pad(a[:,:-5],(5,0))[:,:a.size(1)]
   z=torch.stack([past>d,past==d,past<d,prior>b,prior==b,prior<b],-1)
   t=self.prefix(z.float()*(im&(past>0))[...,None],c)
   c.h=c.h+.024*self.x(t/t.sum(-1,keepdim=True).clamp_min(1))

