"""Periodic channel diffusion with explicit balanced corruption and normalized set prediction."""
from dataclasses import dataclass
import math
import numpy as np
import torch
from torch import nn
import torch.nn.functional as F
from data189 import PAIRS, group_permutation
from model184 import EventDenoiser,Spec

WIDTH=27
LOW=-1e20


def group_ids(mode,n,device):
    if mode=="iid":
        return torch.arange(n*(n+1)//2*WIDTH,device=device).reshape(-1,WIDTH)
    if mode=="periodic":
        return torch.arange(n*(n+1)//2,device=device).unsqueeze(1).expand(-1,WIDTH)
    if mode=="random":
        p=group_permutation(n)
        ids=np.empty(len(p),dtype=np.int64)
        ids[p]=np.arange(len(p))//WIDTH
        return torch.as_tensor(ids,device=device).reshape(-1,WIDTH)
    raise ValueError(mode)


def gather_ids(atoms, mode, table=None):
    table=table if table is not None else {n:group_ids(mode,n,atoms.device) for n in range(1,21)}
    ns=atoms.ne(0).sum(-1).cpu().tolist()
    P=210
    out=[]
    for n in ns:
        g=table[n]
        out.append(F.pad(g,(0,0,0,P-len(g)),value=-1))
    return torch.stack(out)


def corrupt(clean,ids,noise,time):
    valid=ids>=0
    u=noise.gather(1,ids.clamp_min(0).reshape(len(clean),-1)).reshape_as(clean)
    hidden=(u<time[:,None,None])&valid
    state=torch.where(hidden,2,clean.long())
    return state,hidden,valid


def log_dp(logits,unknown, *, all_steps=False):
    k=logits.shape[-1]
    logw=torch.where(unknown,logits,LOW)
    prev=torch.cat([torch.zeros_like(logw[...,:1]),torch.full_like(logw,LOW)],dim=-1)
    steps=[prev] if all_steps else None
    for j in range(k):
        include=prev[...,:-1]+logw[...,j,None]
        exclude=prev[...,1:]
        prev=torch.cat([prev[...,:1],torch.logaddexp(exclude,include)],dim=-1)
        if all_steps:
            steps.append(prev)
    return steps if all_steps else prev


def normalized_set_nll(logits,unknown,selected):
    cardinality=selected.sum(-1,keepdim=True)
    return log_dp(logits,unknown).gather(-1,cardinality).squeeze(-1)-(logits*selected).sum(-1)


def exact_sampler(scores,unknown,target,rand,*,dp=None):
    x=target.clone()
    d=dp if dp is not None else log_dp(scores,unknown,all_steps=True)
    z=torch.where(unknown,scores,LOW)
    values=[]
    for j in range(scores.shape[-1]-1,-1,-1):
        numerator=z[...,j,None]+d[j].gather(-1,(x-1).clamp_min(0))
        denom=d[j+1].gather(-1,x)
        prob=torch.exp((numerator-denom).squeeze(-1).clamp_max(0))
        take=(rand[...,j]<prob)&unknown[...,j]&(x.squeeze(-1)>0)
        values.append(take)
        x=x-take.long().unsqueeze(-1)
    sample=torch.stack(values[::-1],dim=-1)
    return sample


def restrict_count(k,unknown):
    K=torch.arange(k.shape[-1],device=k.device)
    return k.masked_fill(K>unknown.sum(-1,keepdim=True),LOW)


@dataclass(frozen=True)
class Arm:
    noise:str
    loss:str
    sample:str


ARMS={"C1":Arm("iid","bce","bce"),"C2_random":Arm("random","bce","bce"),
      "C3_periodic":Arm("periodic","bce","bce"),"M3":Arm("iid","set","exact"),
      "M4":Arm("periodic","set","exact"),"H1":Arm("periodic","aux","bce")}
AT_INFERENCE={"C1": ("C1","bce"),"C2_random":("C2_random","bce"),
    "C3_periodic":("C3_periodic","bce"),"M3":("M3","exact"),"M4":("M4","exact"),
    "H1":("H1","bce"),"H2":("H1","exact"),"H3":("M4","topk")}


class PairDenoiser(nn.Module):
    def __init__(self,spec):
        super().__init__()
        self.spec=spec
        self.body=EventDenoiser(spec)
        for name in ("slot_pos","status","src","dst","gains","present","u_head","v_head","gain_heads"):
            delattr(self.body,name)
        d=spec.width
        pairs=torch.as_tensor(PAIRS)
        self.register_buffer("left",pairs[:,0],persistent=False)
        self.register_buffer("right",pairs[:,1],persistent=False)
        self.phase=nn.Embedding(2,d)
        self.pair_input=nn.Linear(3*d+2*WIDTH,d)
        self.head=nn.Linear(d,WIDTH+(WIDTH+1))

    def transfer(self,state):
        result=self.body.load_state_dict({k:v for k,v in state.items() if k in self.body.state_dict()},strict=True)
        assert not result.missing_keys and not result.unexpected_keys

    def forward(self,atoms,noisy,r):
        B,P,M=noisy.shape
        if P!=210 or M!=WIDTH:
            raise ValueError("unexpected channel universe")
        node=self.body.element(atoms)+self.body.node_pos.weight
        sa=node[:,self.left]
        sb=node[:,self.right]
        alpha=torch.cat([r[:,None],r.square()[:,None],torch.sin(r*math.pi)[:,None],torch.cos(r*math.pi)[:,None]],1)
        period=self.body.time(alpha).unsqueeze(1)
        inp=torch.cat([sa,sb,sa*sb,(noisy==1).to(node.dtype),(noisy==2).to(node.dtype)],-1)
        slot=self.pair_input(inp)+self.phase((self.left==self.right).long())+period
        pad=torch.cat([atoms==0,atoms[:,self.right]==0],1)
        states=torch.cat([node,slot],1)
        for block in self.body.blocks:
            states=block(states,src_key_padding_mask=pad)
        h=self.body.norm(states[:,self.spec.nodes:])
        positive,k=self.head(h).split((WIDTH,WIDTH+1),-1)
        # Both linear slices participate in all arms. K logits have additional
        # normalized supervision in AUX/SET and affect odds in BCE when coupled.
        positive=positive+.1*(k[...,:WIDTH]+k[...,WIDTH:])
        return positive,k


def loss_eval(logit,k,clean,hidden,mode):
    selected=hidden&clean
    scores=restrict_count(k,hidden)
    count_gold=selected.sum(-1)
    use=hidden.sum(dim=(-1,-2)).clamp_min(1)
    if mode=="set":
        prob_part=normalized_set_nll(logit,hidden,selected)
    else:
        prob_part=(F.binary_cross_entropy_with_logits(logit,clean.float(),reduction="none")*hidden).sum(-1)
    if mode in ("aux","set"):
        lp=F.cross_entropy(scores.transpose(1,2),count_gold,reduction="none")
        prob_part=prob_part+lp*(1. if mode=="set" else .5)
    value=(prob_part.sum(-1)/use).mean()
    if mode=="set":
        predicted_n=scores.argmax(-1,keepdim=True)
        ranks=logit.masked_fill(~hidden,LOW).argsort(dim=-1,descending=True).argsort(dim=-1)
        pred=(ranks<predicted_n)&hidden
    else:
        pred=(logit>0)&hidden
    positive=selected.sum()
    pos_group=(count_gold>0)
    multi_group=(count_gold>=2)
    return value, dict(tp=(pred&selected).sum(),positive=positive,pred=pred.sum(),
        grouped=((pred==selected).all(-1)&pos_group).sum(),groups=pos_group.sum(),
        multi=((pred==selected).all(-1)&multi_group).sum(),multigroups=multi_group.sum(),
        count_abs=(pred.sum(-1)-count_gold).abs().sum(),groups_all=hidden.any(-1).sum())


def choose(logit,k,hidden,policy,rtape,ctape):
    if policy=="bce":
        return (rtape<logit.sigmoid())&hidden
    probs=restrict_count(k,hidden).softmax(-1)
    cdf=probs.double().cumsum(-1)
    target=(cdf<=ctape[...,None]*cdf[...,-1:]).sum(-1,keepdim=True).clamp_max(WIDTH)
    if policy=="topk":
        rank=logit.masked_fill(~hidden,LOW).argsort(dim=-1,descending=True).argsort(dim=-1)
        return (rank<target)&hidden
    if policy!="exact":
        raise ValueError(policy)
    return exact_sampler(logit,hidden,target,rtape)
