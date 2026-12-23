from risk import *
class Classifier(Risk):
 def __init__(self,d):
  super().__init__();self.net=nn.GRU(1,16,batch_first=True);self.out=nn.Linear(16,1)
 def forward(self,x):
  return self.out(self.net(x.unsqueeze(-1))[1][0]).flatten()-2.
