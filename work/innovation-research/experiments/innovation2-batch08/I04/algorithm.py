from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.mix=nn.Parameter(torch.full((2,1,1,D),.02))
 def post(self,i,c):
  if i==3:
   w=c.block
   x=normalize(c.x)*w['ln2'][0][:,:,None]+w['ln2'][1][:,:,None]
   def p(z,key):
    a,b=w[key]
    return z@a[:,None].transpose(-1,-2)+b[:,None,None]
   c.h=c.h+self.mix*(p(F.gelu(p(x,'up')),'down')-c.delta)

