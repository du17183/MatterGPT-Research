from backbone import *
class Method(History):
 def __init__(self):
  super().__init__();self.write=nn.Linear(27,D,bias=False);self.register_buffer('codes',torch.tensor([V[t] for t in read(S)['labels']]))
 def post(self,i,c):
  if i==3:
   t=(c.ids.unsqueeze(-1)==self.codes).float()
   hits=self.prefix(t,c)
   f=self.now(t,c)
   c.h=c.h+.095*self.write(f*hits.log1p())

