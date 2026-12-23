from backbone import *
class Method(Edit):
 def __init__(self):super().__init__();self.expand=nn.Linear(D,128,bias=False);self.proj=nn.Linear(128,D,bias=False)
 def mid(self,i,c):
  if i==5:
   q=self.expand(normalize(c.x))
   k=unhead(c.keys[i])[...,:128];v=unhead(c.values[i])[...,:128]
   z=F.scaled_dot_product_attention(q,k,v,is_causal=c.full,attn_mask=c.mask)
   c.att=c.att+.035*self.proj(z)

