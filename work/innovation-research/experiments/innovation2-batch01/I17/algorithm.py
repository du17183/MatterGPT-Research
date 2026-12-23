from risk import *
class Classifier(Risk):
 def __init__(self,d):
  super().__init__();self.fields=nn.Linear(d,8,bias=False)
  self.unary=nn.Linear(d,1)
 def forward(self,x):
  cross=self.fields(x).square()-F.linear(x.square(),self.fields.weight.square())
  return self.unary(x).flatten()+.5*cross.sum(-1)-3.5
