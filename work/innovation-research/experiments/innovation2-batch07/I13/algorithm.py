from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.temp=nn.Parameter(torch.ones(2,1,1,8,1)*3)
 def mid(self,i,c):
  if i==5:
   q=F.normalize(c.q.unflatten(-1,(8,64)),dim=-1)
   k=F.normalize(c.attns[2].unflatten(-1,(8,64)),dim=-1)
   w=(self.temp*(q@k.transpose(-1,-2))).softmax(-1)
   c.att=c.att+.04*(w@c.attns[1].unflatten(-1,(8,64))).flatten(-2)

