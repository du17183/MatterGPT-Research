from risk import *
class Classifier(Risk):
 def __init__(self,d):
  super().__init__();self.a=nn.Conv1d(1,8,3,padding=1);self.b=nn.Conv1d(8,16,5,padding=2);self.out=nn.Linear(16,1)
 def forward(self,x):
  return self.out(self.b(self.a(x[:,None]).tanh()).amax(-1)).flatten()-2.
