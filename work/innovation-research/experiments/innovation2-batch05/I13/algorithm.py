from core import *
class Method(Plain):
 # Hard latent-variable assignment for fitting; exact marginal at inference.
 def __init__(self,w):
  super().__init__(w);self.mix=nn.Linear(D,3);self.exp=nn.Linear(D,3*N,bias=False)
 def forward(self,x):
  z=F.linear(x,self.w).unsqueeze(-2)+.1*self.exp(x).unflatten(-1,(3,N))
  joint=z.log_softmax(-1)+self.mix(x).log_softmax(-1).unsqueeze(-1)
  if self.training:self.joint=joint
  return torch.logsumexp(joint,-2)
 def loss(self,x,y,r,z):
  pick=y.clamp_min(0).unsqueeze(-1).unsqueeze(-1).expand(-1,-1,3,1)
  best=self.joint.gather(-1,pick).squeeze(-1).amax(-1)
  return average(.8*ce(z,y)-.2*best*(y>=0),y)

