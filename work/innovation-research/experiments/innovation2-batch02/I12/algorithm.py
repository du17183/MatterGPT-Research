from core import *
def make_table(m):
 return m.tok_emb.weight.unsqueeze(0)+m.pos_emb[0,:,None,:]+m.type_emb.weight[1]
def install(loop):
 import textwrap,inspect
 fn=type(loop).transformer
 src=textwrap.dedent(inspect.getsource(fn));a=src.index('    p=self.model.pos_emb');b=src.index('    causal=',a)
 src=src[:a]+"""    x=self.look.index_select(0,index*len(self.d.v)+self.current).expand(2,-1,-1)
"""+src[b:]
 loop.look=make_table(loop.model).flatten(0,1).contiguous()
 scope=vars(sys.modules[fn.__module__]).copy()
 exec(src,scope);loop.transformer=scope['transformer'].__get__(loop)
def unit(dev):
 from types import SimpleNamespace
 m=SimpleNamespace(tok_emb=nn.Embedding(12,32).to(dev),pos_emb=torch.randn(1,5,32,device=dev),type_emb=nn.Embedding(3,32).to(dev))
 table=make_table(m)
 for j in range(5):
  assert torch.equal(table[j],m.tok_emb(torch.arange(12,device=dev))+m.pos_emb[0,j]+m.type_emb.weight[1])
 return dict(exact=True)
