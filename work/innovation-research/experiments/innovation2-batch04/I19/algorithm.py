from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.register_buffer('points',w.new_zeros(128,D));self.register_buffer('labels',w.new_zeros(128,N));self.mix=nn.Parameter(w.new_tensor(.05))
 def prepare(self,data):
  y=data['y'][:32];x=data['x'][:32][y>=0];y=y[y>=0]
  idx=torch.linspace(0,len(y)-1,128,device=x.device).long()
  self.points.copy_(F.normalize(x[idx],dim=-1));self.labels.copy_(F.one_hot(y[idx],N))
 def forward(self,x):
  d=F.normalize(x,dim=-1)@self.points.T
  v,i=d.topk(5,dim=-1)
  r=((10*v).softmax(-1).unsqueeze(-1)*self.labels[i]).sum(-2)
  return F.linear(x,self.w)+self.mix*r
