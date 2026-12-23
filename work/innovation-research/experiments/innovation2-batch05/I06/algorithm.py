from core import *
class Method(Plain):
 def loss(self,x,y,r,z):
  terms=ce(z,y);den=(y>=0).sum();loss=terms.sum()/den
  grad=[]
  for j in range(3):
   mask=(y>=0)&(r==j+1)
   grad.append(torch.autograd.grad((terms*mask).sum()/den,self.w,retain_graph=True)[0])
  alt=torch.zeros_like(self.w)
  for i,g in enumerate(grad):
   q=g
   for j in ((i+1)%3,(i+2)%3):
    h=grad[j]
    q=q-(q*h).sum().clamp_max(0)/h.square().sum().clamp_min(1e-12)*h
   alt=alt+(q-g)
  adjust=(self.w*alt.detach()).sum()
  return loss+(adjust-adjust.detach())

