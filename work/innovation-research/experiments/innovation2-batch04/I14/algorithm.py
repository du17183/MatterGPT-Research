from core import *
class Method(Plain):
 @torch.no_grad()
 def optimize(self,origin,ds):
  x=ds['x'][:32];y=ds['y'][:32];m=y>=0;x=x[m];y=y[m]
  dw=self.w-origin;v=dw.reshape(N,16,-1)
  def value(mask):return -F.cross_entropy(F.linear(x,origin+(v*mask.view(1,16,1)).flatten(1)),y).item()
  mu=torch.zeros(16,device=x.device);count=mu.clone();log=[];score=value(torch.ones_like(mu))
  for i in range(24):
   a=i if i<16 else int((mu+.002/(count.sqrt()+.01)).argmax())
   q=torch.ones_like(mu);q[a]=0
   gain=value(q)-score;log.append(dict(state=count.tolist(),action=a,reward=gain))
   count[a]+=1;mu[a]+=(gain-mu[a])/count[a]
  self.w.copy_(origin+(v*(mu<=0).view(1,16,1)).flatten(1));return log
