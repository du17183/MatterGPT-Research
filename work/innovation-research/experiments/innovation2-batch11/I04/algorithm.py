from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.pool=nn.Linear(D,6)
  self.value=nn.Linear(D,D,bias=False)
 def post(self,i,c):
  if i==3:
   # Six rotated soft codebook coordinates, project out signed lane component.
   j=(torch.arange(c.h.shape[1],device=c.h.device)+getattr(self,'offset',0))%6
   z=normalize(c.h);score=self.pool(z)
   sel=(torch.arange(6,device=z.device)[None,None,:]==j[:,None,None]).float()
   coef=(score.softmax(-1)*sel).sum(-1,keepdim=True)
   c.h=c.h+.06*self.value(z)*coef

