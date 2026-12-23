from core import *
class Method(Plain):
 def loss(self,x,y,r,z):
  # Blind one interleaved channel per group, reconstruct clean distributions
  mask=torch.randint(0,4,x.shape[:-1]+(1,),device=x.device)
  keep=torch.arange(D,device=x.device)%4!=mask
  q=F.linear(x*keep*4/3,self.w)
  d=F.kl_div(q.log_softmax(-1),z.detach().softmax(-1),reduction='none').sum(-1)
  return average(ce(z,y),y)+.2*d[y>=0].mean()
