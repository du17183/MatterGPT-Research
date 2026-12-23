from backbone import *
class Method(History):
 def __init__(self):super().__init__();self.bank=nn.Embedding(16,D);self.register_buffer('atom',torch.tensor([itos.get(i) in read(S)['elements'] for i in range(N+1)]))
 def post(self,i,c):
  if i==4:
   # Unfinished site coverage (remaining endpoint ids in declaration)
   a=self.index[c.ids]*(self.atom[c.ids].long().cumsum(1)>0);r=torch.arange(1,21,device=a.device)
   touched=self.prefix((a[:,:,None]==r).long(),c)>0
   atoms=self.atom[c.ids]
   length=self.prefix(atoms.long(),c)
   left=(length-touched.sum(-1)).clamp(0,15)
   c.h=c.h+.015*self.bank(left)*(self.now(a,c)>0)[...,None]
