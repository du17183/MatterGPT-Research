from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w);self.q=nn.Linear(D,16);self.keys=nn.Parameter(torch.randn(2,12,8)/3)
  self.lin=nn.Linear(D,144,bias=False);self.out=nn.Linear(144,D,bias=False)
 def forward(self,x):
  a,b=torch.einsum('...ki,kji->k...j',self.q(x).unflatten(-1,(2,8)),self.keys).unbind()
  scores=(a.unsqueeze(-1)+b.unsqueeze(-2)).flatten(-2)
  vals,idx=scores.topk(8)
  gates=torch.zeros_like(scores).scatter(-1,idx,vals.softmax(-1))
  return F.linear(x+.2*self.out(gates*F.gelu(self.lin(x))),self.w)

