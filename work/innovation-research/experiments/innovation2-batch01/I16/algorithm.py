from risk import *
class Classifier(Risk):
 def __init__(self,d):
  super().__init__()
  self.r=nn.Parameter(torch.sign(torch.randn(5,d)))
  self.shared=nn.Linear(d,24)
  self.s=nn.Parameter(torch.sign(torch.randn(5,24)))
  self.vote=nn.Parameter(torch.randn(5,24)*.04)
 def forward(self,x):
  return (F.silu(self.shared(x[:,None]*self.r)*self.s)*self.vote).sum(-1)-3.5
 def loss(self,x,y):
  z=self(x);return F.binary_cross_entropy_with_logits(z,y[:,None].expand_as(z))
 def prob(self,x):return self(x).sigmoid().mean(-1)
