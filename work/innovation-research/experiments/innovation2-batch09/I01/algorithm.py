from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.left=nn.Parameter(torch.zeros(2,D,6));self.right=nn.Parameter(torch.randn(2,6,D)*.03);self.mag=nn.Parameter(torch.zeros(2,D,1))
 def pre(self,i,c):
  if i==3:
   p=c.block;w=p['qkv'][0][:,:D]
   h=normalize(c.x)*p['ln1'][0][:,:,None]+p['ln1'][1][:,:,None]
   d=F.normalize(w+self.left@self.right,dim=-1)*(w.norm(dim=-1,keepdim=True)+self.mag)-w
   c.q=c.q+h@d[:,None].transpose(-1,-2)

