from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.left=nn.Parameter(torch.empty(2,D,8));self.right=nn.Parameter(torch.empty(2,8,D))
  self.register_buffer('startL',torch.zeros_like(self.left));self.register_buffer('startR',torch.zeros_like(self.right))
 def prepare(self,kv):
  w=kv.layers[3]['qkv'][0][:,:D]
  u,s,v=torch.linalg.svd(w.cpu(),full_matrices=False)
  self.left.copy_(u[:,:,:8]*s[:,:8].sqrt()[:,None]);self.right.copy_(s[:,:8].sqrt()[:,:,None]*v[:,:8])
  self.startL.copy_(self.left);self.startR.copy_(self.right)
 def pre(self,i,c):
  if i==3:
   a=normalize(c.x)*c.block['ln1'][0][:,:,None]+c.block['ln1'][1][:,:,None]
   def proj(l,r):return (a@r[:,None].transpose(-1,-2))@l[:,None].transpose(-1,-2)
   c.q=c.q+proj(self.left,self.right)-proj(self.startL,self.startR)

