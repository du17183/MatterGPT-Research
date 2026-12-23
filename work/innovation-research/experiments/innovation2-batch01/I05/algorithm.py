from core import *
class Method(nn.Module):
 def __init__(self,w):
  super().__init__()
  self.register_buffer('w',w.clone());self.register_buffer('group',classes.clone())
  self.gain=nn.Parameter(torch.zeros(4));self.u=nn.Parameter(torch.zeros(N,8));self.v=nn.Parameter(torch.randn(8,D)*.03)
 def forward(self,x):
  d=F.normalize(self.w+self.u@self.v,dim=-1)
  return F.linear(x,d*self.w.norm(dim=-1,keepdim=True)*self.gain.exp()[self.group,None])
 loss=Plain.loss
 prepare=Plain.prepare
