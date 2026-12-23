from risk import *
class Classifier(Risk):
 def __init__(self,d):
  super().__init__();self.split=nn.Linear(d,4);self.score=nn.Parameter(torch.zeros(16))
 def forward(self,x):
  a=self.split(x).sigmoid();w=x.new_ones(len(x),1)
  for t in a.unbind(-1):
   w=torch.cat((w*t[:,None],w*(1-t[:,None])),1)
  return w@self.score*3-3.5
