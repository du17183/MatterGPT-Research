from core import *
class Method(Plain):
 def __init__(self,w):
  super().__init__(w)
  words=['^'+itos[i]+'$' for i in range(N)]
  def grams(t):return [t[j:j+n] for n in (2,3) for j in range(len(t)-n+1)]
  vocab=sorted({u for t in words for u in grams(t)})
  a=torch.zeros(N,len(vocab))
  for i,t in enumerate(words):
   for u in grams(t):a[i,vocab.index(u)]+=1
  self.register_buffer('A',F.normalize(a))
  self.f=nn.Linear(D,len(vocab),bias=False)
 def forward(self,x):return F.linear(x,self.w)+.04*(self.f(x)@self.A.T)

