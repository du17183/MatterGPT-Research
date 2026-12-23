from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w)
  self.a=nn.Parameter(torch.randn(16,32,32)/math.sqrt(32));self.b=nn.Parameter(torch.randn(32,16,16)/4)
 def forward(self,x):
  h=torch.einsum('nci,cij->ncj',x.reshape(-1,16,32),self.a)
  h=torch.einsum('nci,icd->ndi',h,self.b)
  return F.linear(x+.025*h.reshape_as(x),self.w)

