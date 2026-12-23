from backbone import *
class Method(History):
 def __init__(self):
  super().__init__();self.register_buffer('atom',torch.tensor([int(itos.get(i) in read(S)['elements']) for i in range(N+1)]))
  self.table=nn.Embedding(N+1,32);self.write=nn.Linear(32,D,bias=False)
 def post(self,i,c):
  if i==3:
   at=self.atom[c.ids];pos=at.cumsum(-1);q=self.now(self.index[c.ids],c)
   links=((pos[:,None,:]==q[:,:,None])&at[:,None,:].bool()&c.valid()).float()
   x=links@self.table(c.ids)
   c.h=c.h+.06*self.write(x)

