from core import *
from risk import Risk
class Classifier(Risk):
 def __init__(self,d):
  super().__init__();self.fc=nn.Linear(d,16);self.u=nn.Linear(16,1);self.register_buffer('freq',torch.linspace(.5,4.,16))
 def forward(self,x):return self.u(torch.cos(self.fc(x)*self.freq)).squeeze(-1)
