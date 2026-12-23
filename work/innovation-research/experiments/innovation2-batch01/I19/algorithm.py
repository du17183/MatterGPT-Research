from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w)
  self.detail=nn.Linear(63,N,bias=False)
 def forward(self,x):
  t=x.unflatten(-1,(64,8)).mean(-1);ds=[]
  for i in range(6):
   a,b=t[...,::2],t[...,1::2]
   ds.append((a-b).abs());t=(a+b)*.5
  return super().forward(x)+.12*self.detail(torch.cat(ds,-1))
