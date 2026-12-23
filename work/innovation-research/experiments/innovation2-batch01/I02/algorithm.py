from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w)
  self.q=nn.Linear(D,32)
  self.keys=nn.Linear(D,32,bias=False)
  self.register_buffer('group',F.one_hot(classes,4).float())
 def forward(self,x):
  s=self.q(x)@self.keys(self.w).T/math.sqrt(32)
  # Equal total mass per vocabulary type, learned within-type salience.
  g=self.group.T.bool()
  a=(s.unsqueeze(-2).masked_fill(~g,-1e4)).softmax(-1).mean(-2)
  return super().forward(x+(a@self.w)*3)
