from backbone import *
class Method(History):
 def __init__(self):super().__init__();self.flux=nn.Sequential(nn.Linear(6,32),nn.SiLU(),nn.Linear(32,D))
 def post(self,i,c):
  if i==3:
   im=self.image[c.ids]
   t=im[:,:,:3];v=self.prefix(torch.cat([t,t.abs()],-1),c)
   q=self.prefix(im[:,:,3:],c)
   c.h=c.h+.035*self.flux(v/(1+q).sqrt())

