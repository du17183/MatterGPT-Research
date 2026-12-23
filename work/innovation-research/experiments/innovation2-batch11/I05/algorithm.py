from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.alphas=nn.Parameter(torch.full((2,1,1,8,1),.018))
  self.register_buffer('map',(torch.arange(8)[None,:]+torch.arange(6)[:,None]+1)%8)
 def mid(self,i,c):
  if i==3:
   j=(torch.arange(c.h.shape[1],device=c.h.device)+getattr(self,'offset',0))%6
   h=c.att.unflatten(-1,(8,64))
   v=h.gather(-2,self.map[j][None,:,None,:,None].expand_as(h))
   c.att=(h+self.alphas*(v-h)).flatten(-2)

