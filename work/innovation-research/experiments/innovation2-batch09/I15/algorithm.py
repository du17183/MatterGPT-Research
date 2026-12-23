from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.proj=nn.Linear(D,16);self.write=nn.Linear(16,D,bias=False)
 def post(self,i,c):
  if i==5:
   # Differentiable shortcut by least reconstruction residual (ridge).
   u=self.proj(normalize(torch.stack(c.hist[1:5],-2)))
   q=self.proj(normalize(c.h)).unsqueeze(-1)
   a=u@u.transpose(-1,-2)+torch.eye(4,device=u.device)*.3
   v=u@q
   # Four Jacobi/Richardson steps with step size bounded by row norm.
   step=a.abs().sum(-1).amax(-1,keepdim=True).reciprocal().unsqueeze(-1)
   s=step*v
   for k in range(3):s=s+step*(v-a@s)
   c.h=c.h+.045*self.write((q-u.transpose(-1,-2)@s).squeeze(-1))

