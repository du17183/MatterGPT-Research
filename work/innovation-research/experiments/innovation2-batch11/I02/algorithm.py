from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.IN=nn.Parameter(torch.randn(6,D)*.01);self.OUT=nn.Parameter(torch.randn(6,D)*.01)
 def pre(self,i,c):
  if i==3:
   j=(torch.arange(c.h.shape[1],device=c.h.device)+getattr(self,'offset',0))%6
   p=c.block
   x=normalize(c.x)*p['ln1'][0][:,:,None]+p['ln1'][1][:,:,None]
   dv=(x*self.IN[j,None])@p['qkv'][0][:,None,2*D:].transpose(-1,-2)
   c.v=(c.v+dv)*(1+self.OUT[j,None])

