from backbone import *
class Method(Adapter):
 def __init__(self):
  super().__init__();self.pred=nn.Linear(D,3)
  self.register_buffer('image',torch.tensor([int(itos[i] in read(S)['labels']) for i in range(N)]))
 def objective(self,l,c,y,m):
  # Auxiliary labels only: future completed-edge count in the remaining supervised sequence.
  z=(self.image[y.clamp_min(0)]*(y>=0)).flip(-1).cumsum(1).flip(-1)
  target=torch.stack([z%2,z%3==0,z%5==0],-1).float()
  val=self.pred(c.hist[4].mean(0)[:,1:])
  return l+.025*F.binary_cross_entropy_with_logits(val[y>=0],target[y>=0])

