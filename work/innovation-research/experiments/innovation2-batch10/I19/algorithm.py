from backbone import *
class Method(History):
 def __init__(self):
  super().__init__();self.f=nn.Linear(4,D,bias=False);self.register_buffer('atom',torch.tensor([itos.get(i) in read(S)['elements'] for i in range(N+1)]))
 def post(self,i,c):
  if i==3:
   # Composition diversity from the declared empirical element histogram.
   x=c.ids
   # Unique atom symbols via bit membership, no access to later elements.
   ids=torch.arange(N,device=x.device)
   seen=self.prefix(((x[:,:,None]==ids)&self.atom[x][:,:,None]).float(),c)
   a=(seen>0).float().sum(-1);b=self.prefix(self.atom[x].float(),c).clamp_min(1)
   u=self.now(self.index[x],c)
   c.h=c.h+.045*self.f(torch.stack([a/b,a/4,(a/b).square(),b/20],-1))*(u>0)[...,None]

