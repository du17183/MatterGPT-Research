from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.mem=nn.Parameter(torch.randn(2,2,1,8,6,64)*.15)
 def mid(self,i,c):
  if i==3:
   k,v=self.mem.unbind()
   p=(heads(c.q)@k.transpose(-2,-1)/8).softmax(-1)
   c.att=c.att+.08*unhead(p@v)

