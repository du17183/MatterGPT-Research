from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.normals=nn.Parameter(torch.randn(4,1,1,1,D).repeat_interleave(2,dim=0)*.05)
 def pre(self,i,c):
  if i==4:
   for u in F.normalize(self.normals,dim=-1).unbind():
    c.k=c.k-2*(c.k*u).sum(-1,keepdim=True)*u

