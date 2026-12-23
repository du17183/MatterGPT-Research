from core import *
import heapq
class Method(Plain):
 def __init__(self,w):
  super().__init__(w)
  self.shift=nn.Linear(D,N-1,bias=False)
  for k in ['left','right']:self.register_buffer(k,torch.zeros(N-1,N))
 def prepare(self,ds):
  y=ds['y'][:192];freq=torch.bincount(y[y>=0],minlength=N).tolist()
  q=[(n+1,[j]) for j,n in enumerate(freq)];heapq.heapify(q)
  for i in range(N-1):
   a,u=heapq.heappop(q);b,v=heapq.heappop(q)
   self.left[i,u]=1;self.right[i,v]=1;heapq.heappush(q,(a+b,u+v))
  assert (self.left*self.right).sum()==0 and (self.left[-1]+self.right[-1]).sum()==N
 def forward(self,x):
  z=F.linear(x,self.w);p=z.softmax(-1)
  score=(p@self.left.T).clamp_min(1e-32).log()-(p@self.right.T).clamp_min(1e-32).log()
  adj=score+.05*self.shift(x)
  return z+(F.logsigmoid(adj)-F.logsigmoid(score))@self.left+(F.logsigmoid(-adj)-F.logsigmoid(-score))@self.right

