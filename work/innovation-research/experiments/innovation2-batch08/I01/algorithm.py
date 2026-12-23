from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.r=nn.Parameter(torch.full((2,1,1,D),.025))
 def pre(self,i,c):
  if i==3:
   x=c.x
   a=x*torch.rsqrt(x.square().mean(-1,keepdim=True)+1e-5)
   w=c.block['qkv'][0]
   d=(a-normalize(x))*self.r*c.block['ln1'][0][:,:,None]
   g=d.flatten(1,2).bmm(w.transpose(1,2)).view(*d.shape[:-1],3*D)
   q,k,v=g.chunk(3,-1);c.q=c.q+q;c.k=c.k+k;c.v=c.v+v

