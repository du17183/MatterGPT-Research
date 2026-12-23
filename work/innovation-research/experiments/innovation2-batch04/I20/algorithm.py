from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);H=torch.zeros(N,27)
  for j,t in itos.items():
   if t in read_labels:
    v=['-o+'.index(a) for a in t]
    for k in range(3):H[j,k*9+v[k]*3+v[(k+1)%3]]=1
  assert H.sum()>0
  self.register_buffer('edges',H.to(w));self.map=nn.Linear(D,27,bias=False);nn.init.zeros_(self.map.weight)
 def forward(self,x):return F.linear(x,self.w)+F.linear(self.map(x),self.edges)
