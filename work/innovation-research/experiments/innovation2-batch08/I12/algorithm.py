from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.mix=nn.Linear(D,4);self.read=nn.Linear(D,48)
  self.experts=nn.Parameter(torch.randn(4,48,D)/8)
 def post(self,i,c):
  if i==5:
   a,ids=self.mix(normalize(c.hist[2])).topk(2,dim=-1)
   weights=torch.zeros_like(c.h[...,:4]).scatter(-1,ids,a.softmax(-1))
   v=self.read(normalize(c.h)).tanh()
   c.h=c.h+.04*torch.einsum('...k,...d,kdf->...f',weights,v,self.experts)

