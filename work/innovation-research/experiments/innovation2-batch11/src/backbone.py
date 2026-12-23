"""The training and incremental paths share the same internal operators. No readout weights are trainable."""
from core import *
from data import model
from types import SimpleNamespace
import inspect
def packed(m,device,b):
 from paired_decode import Packed
 if device=='cuda':return Packed(m,b,'packed')
 scope=dict(vars(sys.modules[Packed.__module__]))
 source=inspect.getsource(Packed).replace('device="cuda"','device="cpu"')
 exec(source,scope)
 return scope['Packed'](m,b,'packed')
def unhead(a):
 return a.transpose(-2,-3).flatten(-2)
def heads(a):
 return a.unflatten(-1,(8,64)).transpose(-2,-3)
def normalize(x):
 return F.layer_norm(x,(512,))
class Edit(nn.Module):
 def pre(self,i,c):pass
 def mid(self,i,c):pass
 def ff(self,i,c):pass
 def post(self,i,c):pass
 def objective(self,l,c,y,m):return l
class Adapter(Edit):
 def __init__(self):
  super().__init__();self.a=nn.Linear(D,24);self.b=nn.Linear(24,D,bias=False)
 def post(self,i,c):
  if i==3:c.h=c.h+.04*self.b(F.gelu(self.a(normalize(c.h))))
def make(n):return Adapter() if n=='mle' else loadmod(n).Method()
class Context(SimpleNamespace):
 def lag(self,delay,layer=None):
  # Selection is causal in both modes. Lag zero includes only the current position.
  v=self.values[self.i if layer is None else layer]
  if self.full:return F.pad(unhead(v),(0,0,delay,0))[:,:,:self.t]
  idx=(self.slot-delay).clamp_min(0)
  return unhead(v.index_select(-2,idx))*(self.slot>=delay)
 def valid(self):
  if self.full:
   r=torch.arange(self.t,device=self.h.device)
   return r[None,:]<=r[:,None]
  return self.mask if self.mask is not None else torch.ones(self.keys[0].size(-2),device=self.h.device,dtype=torch.bool)
 def lookup(self,query,layer):
  q=heads(query)
  return unhead(F.scaled_dot_product_attention(q,self.keys[layer],self.values[layer],attn_mask=self.mask,is_causal=self.full))
def compute(m,kv,a,h,slot=None,cap=None,mask=None,ids=None):
 full=slot is None
 c=Context(ids=ids,full=full,slot=slot,mask=mask,h=h,t=h.size(2),hist=[h],keys=[],values=[],outs=[],attns=[])
 b=h.shape[1];t=h.shape[2]
 def lin(x,w):return kv.project(x.reshape(2,-1,x.size(-1)),w).reshape(2,b,t,-1)
 def norm(x,w):return kv.normalize(x.reshape(2,-1,D),w).reshape(2,b,t,D)
 if hasattr(a,"start"):c.h=a.start(c.h)
 for i,p in enumerate(kv.layers):
  c.i=i;c.x=c.h;c.block=p
  c.q,c.k,c.v=lin(norm(c.x,p['ln1']),p['qkv']).chunk(3,-1)
  a.pre(i,c)
  q,k,v=map(heads,(c.q,c.k,c.v))
  if not full:
   keys,values=kv.cache[i].unbind(0)
   keys.index_copy_(3,slot,k);values.index_copy_(3,slot,v)
   k=keys[..., :cap,:];v=values[..., :cap,:]
  c.keys.append(k);c.values.append(v)
  y=F.scaled_dot_product_attention(q.reshape(2*b,8,t,64),k.reshape(2*b,8,-1,64),v.reshape(2*b,8,-1,64),attn_mask=mask,is_causal=full)
  c.att=y.reshape(2,b,8,t,64).transpose(2,3).reshape(2,b,t,D)
  a.mid(i,c);c.attns.append(c.att)
  c.z=c.x+lin(c.att,p['proj'])
  c.ff_in=norm(c.z,p['ln2']);c.act=F.gelu(lin(c.ff_in,p['up']))
  a.ff(i,c)
  c.delta=lin(c.act,p['down']);c.h=c.z+c.delta
  a.post(i,c)
  c.hist.append(c.h)
 z=m.head(m.ln_f(m.linear(torch.cat(c.h.unbind(0),-1))))
 return z,c
def full(m,kv,a,x,prop,sym):
 types=torch.zeros_like(x[:,:1]);p=m.prop_nn(prop.unsqueeze(1))+m.type_emb(types)
 s=m.sym_nn(sym).unsqueeze(1)+m.type_emb(types+2)
 t=m.tok_emb(x)+m.pos_emb[:,:x.size(1)]+m.type_emb(torch.ones_like(x))
 h=torch.cat((torch.stack([p,s]),t.unsqueeze(0).expand(2,-1,-1,-1)),2)
 z,c=compute(m,kv,a,h,ids=F.pad(x,(1,0),value=N))
 return z[:,1:],c
def connect(kv,a,loop=None):
 m=kv.model
 use_ids=getattr(a,'use_ids',False)
 bank=torch.full((kv.capacity,kv.depth),N,device=m.pos_emb.device,dtype=torch.long)
 def step(position,tokens,indices=None):
  bank[:,position+1:position+2].copy_(tokens)
  return type(kv).step(kv,position,tokens,indices)
 kv.step=step if use_ids else type(kv).step.__get__(kv)
 def run(h,depth,indices=None):
  assert indices is None
  slot=torch.tensor([depth],device=h.device)
  return compute(m,kv,a,h.unsqueeze(2),slot,depth+1,ids=bank[:,:depth+1])[0]
 kv.forward=run
 if loop is None:return
 def transformer(index,cap):
  t=loop.current[:,None];p=m.pos_emb[0].index_select(0,index)
  h=(m.tok_emb(t)+p+m.type_emb(torch.ones_like(t))).unsqueeze(0).expand(2,-1,-1,-1)
  slot=index+1
  if use_ids:bank.index_copy_(1,slot,t)
  return compute(m,kv,a,h,slot,cap,loop.depth_range[:cap]<=slot,bank[:,:cap])[0][:,0]
 loop.transformer=transformer
def inject(loop,n):
 a=make(n)
 a.load_state_dict(torch.load(B/'raw'/f'{n}.pt',map_location='cpu',weights_only=True))
 connect(loop.kv,a.eval().requires_grad_(False).cuda(),loop)
 return loop


class History(Edit):
 use_ids=True
 def __init__(self):
  super().__init__()
  self.register_buffer('index',torch.tensor([int(itos[i])+1 if itos.get(i,'').isdecimal() else 0 for i in range(N+1)]))
  self.register_buffer('image',torch.tensor([[{'o':0,'+':1,'-':-1}[t] for t in itos[i]]+[1] if itos.get(i) in read(S)['labels'] else [0]*4 for i in range(N+1)],dtype=torch.float))
 def now(self,t,c):return t if c.full else t.index_select(1,c.slot)
 def prefix(self,t,c):return self.now(t.cumsum(1),c)
