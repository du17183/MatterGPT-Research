from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.gen=nn.Linear(D,8*4)
 def mid(self,i,c):
  if i==3:
   w=self.gen(normalize(c.x)).unflatten(-1,(8,4)).softmax(-1)
   h=torch.stack([c.lag(d) for d in (0,1,2,3)],-2).unflatten(-1,(8,64)).transpose(-3,-2)
   c.att=c.att+.025*(w.unsqueeze(-1)*h).sum(-2).flatten(-2)

