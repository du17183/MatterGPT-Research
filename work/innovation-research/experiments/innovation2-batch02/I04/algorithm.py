from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);a=torch.zeros(N,N)
  for i,u in itos.items():
   for j,v in itos.items():
    if u in read_labels and v in read_labels and sum(s!=t for s,t in zip(u,v))==1:a[i,j]=1
  self.register_buffer('L',a/a.sum(-1,keepdim=True).clamp_min(1)-torch.diag((a.sum(-1)>0).float()))
  self.mlp=nn.Sequential(nn.Linear(D,24),nn.SiLU(),nn.Linear(24,D))
 def forward(self,x):return F.linear(x,self.w+.01*self.mlp(self.L@self.w)*(self.L.diag()[:,None]))
