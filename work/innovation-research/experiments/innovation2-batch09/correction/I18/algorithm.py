from backbone import *
class Method(History):
 def __init__(self):super().__init__();self.g=nn.Embedding(5,D);self.register_buffer('atom',torch.tensor([itos.get(i) in read(S)['elements'] for i in range(N+1)]))
 def post(self,i,c):
  if i==3:
   # Prefix proportion of completed edges joining the same species.
   x=self.image[c.ids][:,:,3];e=self.index[c.ids]
   a=F.pad(e[:,:-2],(2,0))[:,:e.size(1)]
   b=F.pad(e[:,:-1],(1,0))
   # Aggregate translations strictly by unordered type equality of endpoint atoms.
   # Use the same ordered list of element tokens as the frozen grammar.
   atom=self.atom[c.ids];rank=atom.long().cumsum(1)
   def bind(idx):
    pos=torch.arange(idx.size(1),device=idx.device)
    w=(idx[:,:,None]==rank[:,None,:])&atom[:,None,:]&(pos[None,:]<=pos[:,None])
    return (w.long()*c.ids[:,None,:]).sum(-1)
   src=bind(a);dst=bind(b)
   counts=self.prefix((x.bool()&(src==dst)).long(),c)
   z=(4*counts//self.prefix(x.long(),c).clamp_min(1)).clamp_max(4)
   c.h=c.h+.021*self.g(z)*self.now(x,c)[...,None]
