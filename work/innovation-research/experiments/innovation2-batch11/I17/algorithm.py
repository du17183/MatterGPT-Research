from backbone import *
class Method(History):
 def __init__(self):
  super().__init__();self.f=nn.Linear(6,D,bias=False)
 def post(self,i,c):
  if i==4:
   # Cumulative counts per signed axial orientation, branch conditioned on one projection.
   r=self.image[c.ids][:,:,:3]
   h=self.prefix(torch.cat([(r>0).float(),(r<0).float()],-1),c)
   j=(torch.arange(c.h.shape[1],device=c.h.device)+getattr(self,'offset',0))%6
   delta=h.log1p()-h.log1p().mean(-1,keepdim=True)
   write=delta*(j[:,None,None]==torch.arange(6,device=j.device))
   c.h=c.h+.095*self.f(write)

