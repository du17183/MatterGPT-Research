"""Compute an on-the-fly residual direction from the emitted periodic graph."""
from collections import Counter
import torch
from torch.nn import functional as F

POINTS=(8,32,56,80)
LAYER=3
SCALE=.085


def choose(prefixes,cut,n):
    edge_counts={}
    degrees={}
    for lane,words in prefixes.items():
        counts=Counter()
        deg=[0]*n
        for x,y,_ in zip(words[cut::3],words[cut+1::3],words[cut+2::3]):
            u,v=int(x),int(y)
            counts[(min(u,v),max(u,v))]+=1
            deg[u]+=1
            deg[v]+=1
        edge_counts[lane]=counts
        degrees[lane]=deg
    result={}
    for lane,now in edge_counts.items():
        if not now or lane==min(edge_counts):
            continue
        def overlap(ref):
            other=edge_counts[ref]
            return (now&other).total()/max(1,(now|other).total())
        leader=max((i for i in edge_counts if i<lane),key=overlap)
        if overlap(leader)<.66:
            continue
        # Steer away from shared high-degree endpoints. Evaluate the residual
        # direction on frozen endpoint embeddings and keep one untouched anchor.
        mass=[(1+a+b)**-.5 for a,b in zip(degrees[lane],degrees[leader],strict=True)]
        mean=sum(mass)/n
        weights=[x-mean for x in mass]
        if any(abs(x)>1e-8 for x in weights):
            result[lane]=weights
    return result


def vectors(prefixes,cut,n,stoi,embedding,batch):
    weights=choose(prefixes,cut,n)
    x=embedding.new_zeros((batch,n))
    for lane,row in weights.items():
        x[lane]=torch.as_tensor(row,device=x.device,dtype=x.dtype)
    ids=torch.tensor([stoi[str(i)] for i in range(n)],device=x.device)
    direction=F.normalize(x@embedding.index_select(0,ids),dim=-1)
    return direction,tuple(weights)
