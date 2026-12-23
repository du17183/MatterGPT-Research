"""Combine first-action distributions expressed in one physical atom index space."""
from itertools import product

import torch

KINDS=('anchor_mean','anchor_geometric','orbit_mean','orbit_geometric','orbit_harmonic',
       'anchor_contrast','orbit_contrast','orbit_floor','orbit_ceiling','orbit_rms')
STRENGTHS=(.05,.10,.20,.30,.40)
POLICIES=tuple(product(KINDS,STRENGTHS))


def physical_mix(local,orders,kind,alpha):
    # Each order maps a view's local index to the common physical index.
    p=torch.zeros_like(local).scatter(1,orders,local)
    anchor=p[:1]
    tiny=torch.finfo(p.dtype).tiny
    p=p.clamp_min(tiny)
    anchor=anchor.clamp_min(tiny)
    mean=p.mean(0,keepdim=True)
    q=p[1:]
    if kind=='anchor_mean':
        r=anchor
    elif kind=='orbit_mean':
        r=mean
    elif kind=='orbit_floor':
        r=p.min(0,keepdim=True).values
    elif kind=='orbit_ceiling':
        r=p.max(0,keepdim=True).values
    elif kind=='orbit_rms':
        r=p.square().mean(0,keepdim=True).sqrt()
    elif kind=='orbit_harmonic':
        r=(1/p.clamp_min(1e-15)).mean(0,keepdim=True).reciprocal()
    elif kind in ('anchor_geometric','orbit_geometric','anchor_contrast','orbit_contrast'):
        ref=anchor if kind.startswith('anchor') else mean
        signed=1. if kind.endswith('geometric') else -1.
        z=q.log()+signed*alpha*(ref.log()-q.log()).clamp(-4.,4.)
        transformed=torch.cat((anchor,z.softmax(-1)),dim=0)
        return transformed.gather(1,orders)
    else:
        raise ValueError(kind)
    r=r/r.sum(-1,keepdim=True)
    changed=(1-alpha)*q+alpha*r
    return torch.cat((anchor,changed),dim=0).gather(1,orders)


def top_action_distribution(probability):
    z=probability.log()
    cap=min(50,z.shape[-1])
    boundary=z.topk(cap,dim=-1).values[:,-1:]
    z=z.masked_fill(z<boundary,-torch.inf)
    val,ids=z.sort(dim=-1,descending=True)
    beyond=val.softmax(-1).cumsum(-1)>.9
    beyond=torch.cat((torch.zeros_like(beyond[:,:1]),beyond[:,:-1]),dim=-1)
    return z.masked_fill(beyond.scatter(1,ids,beyond),-torch.inf).softmax(-1)
