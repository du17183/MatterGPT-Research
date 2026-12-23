from core import *
class Lion(torch.optim.Optimizer):
 def __init__(self,params):super().__init__(params,dict(lr=.0005))
 @torch.no_grad()
 def step(self):
  for g in self.param_groups:
   for p in g['params']:
    m=self.state[p].setdefault('moment',torch.zeros_like(p))
    p.mul_(1-.01*g['lr']).add_(m.lerp(p.grad,.1).sign(),alpha=-g['lr'])
    m.lerp_(p.grad,.01)
class Method(Plain):
 def optimizer(self):return Lion(self.parameters())

