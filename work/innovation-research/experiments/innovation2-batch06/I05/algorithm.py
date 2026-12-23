from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.w=nn.Parameter(torch.eye(2)[:,:,None].repeat(1,1,D))
 def post(self,i,c):
  if i==3:c.h=torch.einsum('ijd,jbtd->ibtd',self.w,c.h)

