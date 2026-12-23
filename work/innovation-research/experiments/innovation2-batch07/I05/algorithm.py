from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.left=nn.Parameter(torch.randn(3,D,16)/math.sqrt(D));self.right=nn.Parameter(torch.randn(3,16,D)*.02)
 def post(self,i,c):
  if i==3:
   if self.training:
    a=self.left[random.randrange(3)];b=self.right[random.randrange(3)]
   else:a=self.left.mean(0);b=self.right.mean(0)
   c.h=c.h+.12*(F.gelu(normalize(c.h)@a)@b)

