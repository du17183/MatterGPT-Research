from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.compress=nn.Linear(4*D,24,bias=False);self.back=nn.Linear(24,D,bias=False)
 def post(self,i,c):
  if i==5:
   # Compare the same attention head across multiple depths using signed Hadamard contrasts.
   a,b,d,e=[c.attns[j] for j in (0,2,3,5)]
   w=torch.cat([a+b+d+e,a-b+d-e,a+b-d-e,a-b-d+e],-1)/2
   c.h=c.h+.04*self.back(F.gelu(self.compress(w.tanh())))

