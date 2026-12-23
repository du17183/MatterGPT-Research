from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.register_buffer('order',torch.tensor([V[str(i)] for i in range(len(read(S)['indices']))]))
 def loss(self,x,y,r,z):
  ok=(r==1)|(r==2);ok=ok&(y!=V['<'])
  y0=y[ok];pos=y0[:,None]==self.order
  cum=z[ok][:,self.order].softmax(-1).cumsum(-1)
  return average(ce(z,y),y)+.12*(cum-pos.float().cumsum(-1)).square().mean()
