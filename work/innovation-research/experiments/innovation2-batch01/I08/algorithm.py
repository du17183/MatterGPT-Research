from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w)
  self.register_buffer('codes',torch.tensor([['-o+'.index(c) for c in itos[i]] if itos[i] in read_labels else [0,0,0] for i in range(N)]))
 def loss(self,x,y,r,z):
  m=r==3; target=self.codes[y[m]]
  p=z[m].softmax(-1) @ F.one_hot(self.codes,3).flatten(1).float()
  loss=-p.view(-1,3,3).gather(-1,target.unsqueeze(-1)).clamp_min(1.e-9).log().mean()
  return average(ce(z,y),y)+.2*loss
