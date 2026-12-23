from core import *
class Method(Plain):
 @torch.no_grad()
 def optimize(self,origin,ds):
  # Discrete Markov chain annealing over vocabulary row moves
  m=ds['y'][:192];x=ds['x'][:192][m>=0][::12];y=m[m>=0][::12]
  delta=self.w-origin
  z=F.linear(x,origin);state=torch.zeros(N,device=x.device)
  score=float(F.cross_entropy(z,y));best=(score,state.clone());log=[]
  for i in range(24):
   token=int(y[torch.randint(0,len(y),(1,))]);sign=1.-2*state[token]
   z1=z.clone();z1[:,token]+=sign*(x@delta[token]);v=float(F.cross_entropy(z1,y))
   ok=float(torch.rand(1))<math.exp(min(0.,(score-v)*1000*(i+1)))
   log.append(dict(state=state.nonzero().flatten().tolist(),action=token,reward=score-v,accepted=ok))
   if ok:z=z1;score=v;state[token]+=sign
   if score<best[0]:best=(score,state.clone())
  self.w.copy_(origin+delta*best[1][:,None]);return log
