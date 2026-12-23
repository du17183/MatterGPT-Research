from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.d=nn.Linear(D,16);self.u=nn.Linear(16,D)
 def post(self,i,c):
  if i==5:
   j=(torch.arange(c.h.shape[1],device=c.h.device)+getattr(self,'offset',0))%6
   # Condition the mixing frequency on the branch.
   v=torch.stack(c.hist[1:6]);a=torch.arange(1,6,device=j.device)
   w=(math.pi*(j[None]+1)*a[:,None]/7).sin()
   h=(self.d(normalize(v))*w[:,None,:,None,None]).sum(0)
   c.h=c.h+.025*self.u(h.tanh())

