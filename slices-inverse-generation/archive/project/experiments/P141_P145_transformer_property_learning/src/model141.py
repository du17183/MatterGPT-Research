"""Load frozen MatterGPT models and implement training-only objective adapters."""
from collections import Counter
from functools import lru_cache
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from p141core import SYSTEMS, WINDOW, TOL, dual_identity, sha, vocab, V4, P

PAD=-100
rng_vocab=vocab()
BOS=rng_vocab[">"]
EOS=rng_vocab["<"]


@lru_cache(maxsize=50_000)
def sequence(text):
    return tuple(rng_vocab[w] for w in text.split())+(EOS,)


def native_dual(checkpoint, device="cpu"):
    from model import MatterGPT, MatterGPTConfig
    assert Path(__import__("model").__file__).resolve()==(V4/"model.py").resolve()
    p=dict(checkpoint["params"])
    p["use_flash_attn"]=False
    m=MatterGPT(MatterGPTConfig(**p))
    assert sha(checkpoint["path"])==checkpoint["sha256"]
    state=torch.load(checkpoint["path"],map_location="cpu",weights_only=True)
    if "model" in state:
        state=state["model"]
    assert m.prop_nn.weight.shape==(p["n_embd"],p["num_props"])
    m.load_state_dict(state,strict=True)
    assert sum(x.numel() for x in m.parameters())==checkpoint["parameters"]
    return m.to(device)


@lru_cache(maxsize=1)
def grammar_objects():
    from constraints import Grammar
    from mask30 import Masks, Prefix
    g=Grammar(rng_vocab)
    return g,Masks(g),Prefix


@lru_cache(maxsize=35000)
def event_ids(tokens):
    """Replay C2 prefix and label the first period edge entirely in the future."""
    g,m,Prefix=grammar_objects()
    state=Prefix(g)
    roles=[]
    starts=[]
    pending=None
    support=[]
    for j,t in enumerate(tokens):
        role=state.phase
        before=m.allowed_ids(state,WINDOW-j)
        if t not in before:
            raise ValueError(f"token {t}@{j} outside frozen C2")
        roles.append(role)
        support.append(before)
        word=g.itos[t]
        state.append(word)
        if role in ("atoms","edge") and state.phase=="second":
            pending=j
        elif role=="image" and state.phase=="edge":
            assert pending==j-2
            u,v,im=(g.itos[k] for k in tokens[pending:j+1])
            if int(u)>int(v):
                u,v=v,u
                im=im.translate(str.maketrans("+-","-+"))
            if u==v:
                im=min(im,im.translate(str.maketrans("+-","-+")))
            starts.append((pending,(rng_vocab[u],rng_vocab[v],rng_vocab[im])))
    if state.phase!="ended":
        raise ValueError("C2 replay did not finish")
    position=0
    labels=[]
    fixed=[]
    spans=[]
    for j,_ in enumerate(tokens):
        while position<len(starts) and starts[position][0]<j:
            position+=1
        if position>=len(starts) or j+2>=len(tokens):
            labels.append((PAD,)*3);fixed.append((PAD,)*3)
            continue
        (k,triple)=starts[position]
        labels.append(triple);fixed.append(tokens[j:j+3]);spans.append(k-j+1)
    return tuple(roles),tuple(labels),tuple(fixed),tuple(support),tuple(spans)


def batch(rows,device,event=False,constrained=False):
    ts = [sequence(r["seq"]) for r in rows]
    n=max(map(len,ts))
    if n>WINDOW:raise ValueError(n)
    x=torch.full((len(rows),n),EOS,dtype=torch.long)
    y=torch.full_like(x,PAD)
    e=torch.full((len(rows),n,3),PAD,dtype=torch.long) if event else None
    f=torch.full_like(e,PAD) if event else None
    support=torch.ones((len(rows),n,len(rng_vocab)),dtype=torch.bool) if constrained else None
    for j,a in enumerate(ts):
        x[j,:len(a)]=torch.tensor((BOS,)+a[:-1])
        y[j,:len(a)]=torch.tensor(a)
        if event or constrained:
            roles,al,fi,allowed,spans=event_ids(a)
            if event:
                e[j,:len(a)]=torch.tensor(al)
                f[j,:len(a)]=torch.tensor(fi)
            if constrained:
                for k,ids in enumerate(allowed):
                    support[j,k]=False
                    support[j,k,list(ids)]=True
    props=torch.tensor([r["prop"] for r in rows],dtype=torch.float32,device=device)
    sym=torch.eye(7,device=device)[[SYSTEMS.index(r["system"]) for r in rows]]
    return x.to(device),y.to(device),props,sym,(e.to(device) if event else None),(f.to(device) if event else None),(support.to(device) if constrained else None)


def nll(z,y,legal=None):
    z=z.float()
    if legal is not None:
        valid=y.ne(PAD)
        assert bool(legal.gather(-1,y.masked_fill(~valid,0)[...,None])[...,0][valid].all())
        z=z.masked_fill(~legal,float("-inf"))
    v=F.cross_entropy(z.flatten(0,1),y.flatten(),ignore_index=PAD,reduction="none").view_as(y)
    return v.sum(-1),y.ne(PAD).sum(-1)


def rank_loss(scores,d,m):
    """All scheduled query levels have the same source identifier and structure prefix."""
    if m=="T01_MLE":return -scores[:,0].mean()
    if m=="T01_NCE":
        aux=F.cross_entropy(scores/.10,torch.zeros(len(scores),dtype=torch.long,device=scores.device))
        return -scores[:,0].mean()+.1*aux
    margin=torch.full_like(d[:,1:],.02) if m=="T01_Fixed" else (.02*d.diff(dim=1)).clamp(.005,.08)
    if m not in ("T01_Fixed","T01_Continuous"):raise ValueError(m)
    return -scores[:,0].mean()+.25*F.softplus((margin-scores[:,:-1]+scores[:,1:])/.10).mean()*.10


def rank_forward(model,rows,device,mode):
    x,y,c,s,*_=batch(rows,device)
    queries=torch.tensor([[r["prop"],r["mid"],r["far"]] for r in rows],device=device,dtype=torch.float32)
    distances=torch.tensor([r["distance"] for r in rows],device=device,dtype=torch.float32)
    xb=x.repeat_interleave(3,dim=0);yb=y.repeat_interleave(3,dim=0)
    sb=s.repeat_interleave(3,dim=0)
    z=model(xb,prop=queries.flatten(0,1),sym=sb)[0]
    val,nt=nll(z,yb)
    scores=-(val/nt).view(-1,3)
    loss=rank_loss(scores,distances,mode)
    return loss,dict(main_nll=float(-scores[:,0].mean().detach()),order_accuracy=float((scores[:,0]>scores[:,2]).float().mean().detach()),
                 ordered_3=float(((scores[:,0]>scores[:,1]) & (scores[:,1]>scores[:,2])).float().mean().detach()),
                 tokens=int(nt.sum()),nominal_positions=int(xb.numel()))


class EventModel(nn.Module):
    def __init__(self, backbone, mode):
        super().__init__()
        from model import Block
        self.base=backbone
        self.mode=mode
        w=backbone.config.n_embd
        # Common auxiliary capacity and hidden computation for the exact fixed/semantic contrast.
        self.context=Block(backbone.config) if mode=="T02_K2" else None
        if self.context is not None:
            self.context.apply(backbone._init_weights)
            for layer in (self.context.attn.proj,self.context.mlp[2]):
                nn.init.zeros_(layer.weight);nn.init.zeros_(layer.bias)
        self.fields=nn.ModuleList(nn.Linear(w,len(rng_vocab)) for _ in range(3)) if mode in ("T02_Fixed","T02_Event") else None

    def forward(self,x,c,s):
        h=[]
        def grab(_m,_xs,z):
            h.append(z[:,1:])
        if self.mode=="T02_MLE":
            return self.base(x,prop=c,sym=s)[0],()
        use=self.base.ln_f.register_forward_hook(grab)
        try:z=self.base(x,prop=c,sym=s)[0]
        finally:use.remove()
        assert len(h)==1 and h[0].shape[:2]==x.shape
        if self.context is not None:
            k,_=self.context(h[0])
            return z,(self.base.head(k),)
        return z,tuple(q(h[0]) for q in self.fields)


def event_forward(model,rows,device):
    x,y,c,s,e,f,_=batch(rows,device,event=True)
    z,aux=model(x,c,s)
    v,nt=nll(z,y)
    main=v.sum()/nt.sum()
    auxloss=torch.zeros((),device=device)
    accuracy=None
    used=0
    if model.mode=="T02_K2":
        target=y[:,1:]
        a=aux[0][:,:-1]
        val,n=nll(a,target)
        auxloss=val.sum()/n.sum()
        used=int(n.sum())
        accuracy=float(((a.argmax(-1)==target)&target.ne(PAD)).sum().detach()/max(1,used))
    elif aux:
        target=e if model.mode=="T02_Event" else f
        assert torch.equal(e.ne(PAD),f.ne(PAD))
        total=0
        acc=0
        for k,z1 in enumerate(aux):
            t=target[:,:,k]
            val,n=nll(z1,t)
            total=total+val.sum()
            used+=int(n.sum())
            acc+=int(((z1.argmax(-1)==t)&t.ne(PAD)).sum())
        assert used>0
        auxloss=total/used;accuracy=acc/used
    return main+.25*auxloss,dict(main_nll=float(main.detach()),aux_nll=float(auxloss.detach()),
                       aux_accuracy=accuracy,aux_targets=used,tokens=int(nt.sum()),nominal_positions=int(x.numel()))


def make_pref_examples(rows):
    def ex(r,k):
        return {"seq":r[k+"_text"],"prop":r["condition"],"system":r["system"],"prompt":r["prompt"]}
    return [ex(r,"chosen") for r in rows]+[ex(r,"rejected") for r in rows]


def preference_logprob(model, rows, device):
    examples=make_pref_examples(rows)
    x,y,c,s,_,_,mask=batch(examples,device,constrained=True)
    for j,r in enumerate(examples):
        forced=r["prompt"]
        assert y[j,:len(forced)].tolist()==forced
        y[j,:len(forced)]=PAD
    z=model(x,prop=c,sym=s)[0]
    n,nt=nll(z,y,mask)
    return -n,nt


def preference_loss(lp,length, ref, rows, mode):
    cho,rej=lp.chunk(2)
    n,_=length.chunk(2)
    rn=-cho/n
    if mode=="T03_MLE":return -(lp/length).mean(),None
    if mode=="T03_SFT":return rn.mean(),None
    a=torch.tensor([r["rejected_error"]-r["chosen_error"] for r in rows],dtype=lp.dtype,device=lp.device)
    w=(1+a).clamp(.5,2.)
    w=w/w.mean()
    if mode=="T03_RWSFT":return (w*rn).mean(),None
    good,bad=ref.chunk(2)
    d=(cho-good)-(rej-bad)
    loss=F.softplus(-.05*d)
    if mode=="T03_Weighted":loss=loss*w
    elif mode!="T03_DPO":raise ValueError(mode)
    return loss.mean(),float((d>0).float().mean().detach())
