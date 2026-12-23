from backbone import *
class Method(History):
 def __init__(self):
  super().__init__();self.f=nn.Linear(D,D,bias=False);self.register_buffer('atom',torch.tensor([itos.get(i) in read(S)['elements'] for i in range(N+1)]))
 def post(self,i,c):
  if i==5:
   # Conditional token-specific recall of one declared element, shifted permanently by lane id.
   elems=(torch.arange(c.h.shape[1],device=c.h.device)+getattr(self,'offset',0))%6
   z=self.atom[c.ids];rank=z.long().cumsum(-1)
   count=self.prefix(z.long(),c).clamp_min(1)
   target=1+elems[:,None]%count
   valid=c.valid()
   match=(rank[:,None,:]==target[:,:,None])&z[:,None,:]&valid
   read=match.float()@unhead(c.values[1])
   c.h=c.h+.02*self.f(read)*(self.now(self.index[c.ids],c)>0)[...,None]

