from paths14 import *
import torch,math
from torch import nn
import torch.nn.functional as F
CFG=read(C/'protocol.json')
LINES=np.stack([np.moveaxis(np.arange(27).reshape(3,3,3),i,2).reshape(9,3) for i in range(3)])
BIT=((np.arange(8)[:,None]>>np.arange(3))&1)
def random_groups():
 # P189 exact fixed random permutation, including all 27 physical slots per pair.
 r=np.zeros((21,210,27),dtype=np.int64)
 for n in range(1,21):
  m=n*(n+1)//2
  seed=int(sha(json.dumps(('frozen random grouping',n),sort_keys=True))[:15],16)
  perm=np.random.default_rng(seed).permutation(m*27)
  r[n,:m].reshape(-1)[perm]=np.arange(m*27)//27
 return r
class Block(nn.Module):
 def __init__(self,d,heads):
  super().__init__();self.h=heads; self.qkv=nn.Linear(d,3*d);self.out=nn.Linear(d,d)
  self.norm=nn.LayerNorm(d);self.ff=nn.Sequential(nn.LayerNorm(d),nn.Linear(d,3*d),nn.GELU(),nn.Linear(3*d,d))
 def forward(self,x,mask):
  b,s,d=x.shape
  q,k,v=self.qkv(self.norm(x)).reshape(b,s,3,self.h,d//self.h).permute(2,0,3,1,4).unbind(0)
  a=F.scaled_dot_product_attention(q,k,v,attn_mask=mask)
  x=x+self.out(a.transpose(1,2).reshape(b,s,d));return x+self.ff(x)
class GraphFlow(nn.Module):
 def __init__(self,arm):
  super().__init__();self.arm=arm; d=CFG['width'];self.joint=arm=='A3'
  def buf(k,v):self.register_buffer(k,torch.as_tensor(v),persistent=False)
  buf('u',np.array(PAIRS)[:,0]);buf('v',np.array(PAIRS)[:,1])
  live=(self.u!=self.v)[:,None]|(torch.arange(27)<13)
  buf('channels',live);buf('group',random_groups())
  buf('lines',LINES);buf('bits',BIT);buf('inverse',np.argsort(LINES.reshape(3,27),axis=1))
  buf('legal',~((~live[:,self.lines]).unsqueeze(-2)&self.bits.bool()).any(-1))
  buf('powers',torch.tensor([1,2,4]))
  self.element=nn.Embedding(max(ST.values())+1,d,padding_idx=0);self.place=nn.Embedding(20,d)
  self.time=nn.Sequential(nn.Linear(13,d),nn.SiLU(),nn.Linear(d,d))
  self.input=nn.Linear(3*d+54+1,d)
  self.blocks=nn.ModuleList([Block(d,CFG['heads']) for _ in range(CFG['depth'])])
  self.norm=nn.LayerNorm(d);self.head=nn.Linear(d,219 if self.joint else 27)
 def valid(self,node):
  m=node.shape[1];p=m*(m+1)//2
  return node[:,self.v[:p]].ne(0).unsqueeze(-1)&self.channels[:p]
 def forward(self,node,energy,phase,x,t,keep):
  b,n=node.shape;p=x.shape[1];l=self.u[:p];r=self.v[:p]
  nodevec=self.element(node)+self.place.weight[:n]
  u=nodevec[:,l];v=nodevec[:,r]
  ts=torch.stack([t,t*t,(math.pi*t).sin(),(math.pi*t).cos(),((energy+1.5)/1.5)*keep,keep],1)
  cond=self.time(torch.cat([ts,phase],1))[:,None]
  selfidx=(l==r)[None,:,None].expand(b,-1,-1)
  pairs=self.input(torch.cat([u,v,u*v,x.eq(1),x.eq(2),selfidx],-1))
  h=torch.cat([nodevec,pairs],dim=1)+cond
  mask=torch.cat([node.ne(0),node[:,r].ne(0)],1)[:,None,None,:]
  for layer in self.blocks:h=layer(h,mask)
  return self.head(self.norm(h[:,n:])).float()
 def distributions(self,out):
  b,p,_=out.shape
  mix=out[...,:3].log_softmax(-1)
  scores=out[...,3:].reshape(b,p,3,9,8)
  return mix,scores.masked_fill(~self.legal[:p],-torch.inf).log_softmax(-1)
 def logprob(self,out,y):
  a,l=self.distributions(out)
  ids=(y[...,self.lines].long()*self.powers).sum(-1)
  scores=l.gather(-1,ids.unsqueeze(-1)).squeeze(-1).sum(-1)
  return torch.logsumexp(a+scores,dim=-1)
 def marginals(self,out):
  a,l=self.distributions(out)
  bit=(l.exp()@self.bits.float()).flatten(-2)
  return (bit.gather(-1,self.inverse.expand_as(bit))*a.exp().unsqueeze(-1)).sum(-2)
 def draw_group(self,out,g):
  a,l=self.distributions(out); b,p=a.shape[:2]
  def cat(lp):
   u=torch.rand((*lp.shape[:-1],1),generator=g,device=lp.device)
   # Last nonzero support remains legal even at the roundoff boundary.
   cum=lp.exp().cumsum(-1);return (u*cum[...,-1:]>=cum).sum(-1).clamp_max(lp.shape[-1]-1)
  axis=cat(a)
  line=l.gather(2,axis[:,:,None,None,None].expand(-1,-1,1,9,8)).squeeze(2)
  bits=self.bits[cat(line)].flatten(-2)
  return bits.gather(-1,self.inverse[axis]).bool()
 def loss(self,node,en,phase,y,t,tape,src,keep):
  mask=self.valid(node); n=node.ne(0).sum(1)
  if self.arm in ('A1','A1g'):
   t=t*.9
   if self.arm=='A1':
    tape=tape.flatten(1).gather(1,self.group[n,:y.shape[1]].flatten(1)).reshape_as(y)
   hidden=tape>=t[:,None,None]
   x=torch.where(mask,torch.where(hidden,2,y.long()),0)
  else:
   choose=tape[:,:,:1] if self.joint else tape
   x=torch.where(choose<t[:,None,None],y,src)&mask
  out=self(node,en,phase,x,t,keep if self.arm=='A1g' else torch.ones_like(en))
  if self.joint:
   per=-self.logprob(out,y)
   num=(per*mask.any(-1)).sum(-1)
  else:
   if self.arm in ('A1','A1g'):mask=mask&hidden
   num=(F.binary_cross_entropy_with_logits(out,y.float(),reduction='none')*mask).sum((1,2))
  return (num/mask.sum((1,2)).clamp_min(1)).mean()
 @torch.inference_mode()
 def generate(self,node,en,phase,steps,seed,ablate=False):
  mask=self.valid(node); b,p,w=mask.shape;device=node.device;ones=torch.ones_like(en)
  g=torch.Generator(device=device).manual_seed(seed)
  # Decision tapes drawn before the endpoint RNG so ablations share proposal clocks.
  def u(shape):return torch.rand(shape,device=device,generator=g)
  raw=u((b,p,w))
  if self.arm in ('A1','A1g'):
   x=mask.long()*2
   if self.arm=='A1':raw=raw.flatten(1).gather(1,self.group[node.ne(0).sum(1),:p].flatten(1)).reshape_as(raw)
   reveal=(raw*steps).long()
  else:
   x=(raw<CFG['source_p'])&mask
   clocks=u((steps,b,p,1 if self.joint else 27))
  for j in range(steps):
   t=ones*(j/steps)
   if self.arm=='A1g':
    both=self(node.repeat(2,1),en.repeat(2),phase.repeat(2,1),x.repeat(2,1,1),t.repeat(2),torch.cat([ones,ones*0]))
    a,c=both.chunk(2);out=2*a-c
   else:out=self(node,en,phase,x,t,ones)
   if self.arm in ('A1','A1g'):
    x=torch.where((reveal==j)&mask,(u(x.shape)<out.sigmoid()).long(),x)
   else:
    if self.joint and not ablate:y=self.draw_group(out,g)
    else:y=u(x.shape)<(self.marginals(out) if self.joint else out.sigmoid())
    x=torch.where(clocks[j]<1/(steps-j),y,x)&mask
  return x
def phases(ph):return (ph[:,None]==torch.arange(7,device=ph.device)).float()
def load_data(device):
 a=np.load(D/'samples.npz');nodes=torch.tensor(a['nodes'],device=device,dtype=torch.long)
 codes=torch.tensor(a['codes'],device=device,dtype=torch.long)
 y=((codes[...,None]>>torch.arange(27,device=device))&1).bool()
 return nodes,torch.tensor(a['energy'],device=device),phases(torch.tensor(a['phase'],device=device)),y
def noises(y,g):
 def rnd(shape):return torch.rand(shape,generator=g,device=y.device)
 return rnd((len(y),)),rnd(y.shape),rnd(y.shape)<CFG['source_p'],(rnd((len(y),))>=.15).float()
