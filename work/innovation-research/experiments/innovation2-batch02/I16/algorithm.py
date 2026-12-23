from risk import *
class Classifier(Risk):
 def __init__(self,d):
  super().__init__();self.a=nn.Linear(d,2)
 def concentrations(self,x):return F.softplus(self.a(x))+x.new_tensor([20.,.5])
 def forward(self,x):
  b=self.concentrations(x);return b[:,1].log()-b[:,0].log()
 def loss(self,x,y):
  b=self.concentrations(x);s=b.sum(-1)
  return (s.digamma()-b.gather(1,y.long()[:,None]).flatten().digamma()+.005*b.sum(-1)).mean()
