from core import *
class Method(Plain):
 def loss(self,x,y,r,z):
  # Match second moments of two halves within the same role
  aux=0.
  for k in (1,2,3):
   q=z[r==k].softmax(-1);u,v=q[::2],q[1::2]
   aux=aux+(u.T@u/len(u)-v.T@v/len(v)).square().sum()
  return average(ce(z,y),y)+.1*aux
