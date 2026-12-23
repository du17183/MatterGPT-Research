from core import *
class Method(Plain):
 def forward(self,x):return F.linear(F.dropout(x,.08,self.training),self.w)
 def loss(self,x,y,r,z):
  h=self(x);a=z.log_softmax(-1);b=h.log_softmax(-1)
  kl=((a.exp()-b.exp())*(a-b)).sum(-1)/2
  return average((ce(z,y)+ce(h,y))/2+.1*kl*(y>=0),y)

