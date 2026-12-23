from core import *
class Method(nn.Module):
 def __init__(self,w):
  super().__init__();self.register_buffer('w',w.clone());self.theta=nn.Parameter(torch.zeros(3,256))
 def forward(self,x):
  a=self.w
  for i,s in enumerate([1,8,64]):
   t=self.theta[i].reshape(1,-1,s);co=t.cos();si=t.sin()
   u,v=a.reshape(N,-1,2,s).unbind(-2)
   a=torch.stack((u*co-v*si,u*si+v*co),-2).reshape(N,D)
  return F.linear(x,a)
 loss=Plain.loss
 prepare=Plain.prepare
