from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.proj=nn.Linear(D,32);self.out=nn.Linear(32,D);self.bias=nn.Parameter(torch.zeros(2,1,1,32))
 def post(self,i,c):
  if i==4:
   x=self.proj(normalize(c.h));y=self.proj(normalize(c.hist[2]))
   # Project each new depth increment onto the orthogonal complement of the shallow component.
   u=F.normalize(y,dim=-1)
   res=x-u*(x*u).sum(-1,keepdim=True)
   c.h=c.h+.065*self.out(res+self.bias)

