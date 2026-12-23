from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.s=nn.Linear(D,16);self.t=nn.Linear(D,16);self.read=nn.Linear(16,D)
 def post(self,i,c):
  if i==5:
   j=(torch.arange(c.h.shape[1],device=c.h.device)+getattr(self,'offset',0))%6
   # Lane selects a distinct point in the early-to-late representation segment.
   a=self.s(normalize(c.hist[1]));b=self.t(normalize(c.h))
   q=j[None,:,None,None].float()/5
   # Curvature correction relative to straight interpolation of activations.
   v=((1-q)*a+q*b).tanh()-(1-q)*a.tanh()-q*b.tanh()
   c.h=c.h+.1*self.read(v)

