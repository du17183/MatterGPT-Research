from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.kappa=nn.Parameter(torch.full((2,1,8,1,1),4.))
 def mid(self,i,c):
  if i==4:
   k=F.normalize(c.keys[i-1],dim=-1)
   score=F.normalize(heads(c.q),dim=-1)@k.transpose(-1,-2)
   shifted=F.pad(score[...,:-1],(1,0))
   gate=(self.kappa*shifted).masked_fill(~c.valid(),-torch.inf).softmax(-1)
   # Values at j are successors of the key at j-1.
   value=c.values[i]
   valid=torch.arange(value.size(-2),device=c.h.device)>0
   c.att=c.att+.02*unhead(gate@(value*valid[:,None]))

