from risk import *
class Classifier(Risk):
 def __init__(self,d):
  super().__init__();self.f=nn.Linear(d,32);self.last=nn.Linear(32,1)
 def forward(self,x):return self.last(F.softplus(self.f(x))).flatten()-2
 def loss(self,x,y):
  z=self(x);p=z.sigmoid()
  term=torch.where(y.bool(),(1-p).pow(1.5),p.pow(2.5))
  return (term*F.binary_cross_entropy_with_logits(z,y,reduction='none')).mean()
