from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.d=nn.Linear(D,24);self.u=nn.Linear(24,D)
 def post(self,i,c):
  if i==6:
   j=(torch.arange(c.h.shape[1],device=c.h.device)+getattr(self,'offset',0))%6
   # Soft alignment of two paths by direction similarity.
   z=[c.hist[k]-c.hist[k-1] for k in range(1,7)]
   ref=normalize(c.h)
   cos=torch.stack([F.cosine_similarity(ref,t,dim=-1) for t in z],-1)
   vote=(cos*(j[None,:,None,None]-2.5)*3).softmax(-1)
   r=(torch.stack(z,-2)*vote[...,None]).sum(-2)
   c.h=c.h+.055*self.u(F.gelu(self.d(normalize(r))))

