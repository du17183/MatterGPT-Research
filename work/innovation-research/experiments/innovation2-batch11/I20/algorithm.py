from backbone import *
class Method(History):
 def __init__(self):
  super().__init__();self.f=nn.Linear(3,D,bias=False)
 def post(self,i,c):
  if i==4:
   # The six axis permutations define different coordinate frames inside the adapter only.
   x=self.image[c.ids][:,:,:3]
   h=self.prefix(x,c);j=(torch.arange(c.h.shape[1],device=c.h.device)+getattr(self,'offset',0))%6
   order=(j[:,None]//2+torch.arange(3,device=j.device)*(1-2*(j[:,None]%2)))%3
   t=h.gather(-1,order[:,None,:].expand_as(h))
   c.h=c.h+.068*self.f((t-h.mean(-1,keepdim=True)).tanh())

