"""Bounded mid-decode sampling expansion triggered by quotient graph similarity."""
from collections import Counter
from itertools import product

CHECKPOINTS=(32,48,64,80)
WINDOWS=(8,16,24,32,48)
SIGNALS={
 'indexed_lo':('edge',.60,False),'indexed_med':('edge',.75,False),'indexed_hi':('edge',.90,False),
 'quotient_lo':('quotient',.65,False),'quotient_med':('quotient',.8,False),
 'quotient_hi':('quotient',.95,False),
 'typed_shift':('typed_shift',.80,False),'typed_degree':('typed_degree',.85,False),
 'persistent_idx':('edge',.75,True),'persistent_quotient':('quotient',.8,True),
}
POLICIES=tuple(product(SIGNALS,WINDOWS))


def summaries(words):
    cut=next(i for i,w in enumerate(words) if w.isdecimal())
    species=tuple(w for w in words[:cut] if w.isalpha() and w[0].isupper() and len(w)<=2)
    graph=words[cut:]
    graph=graph[:3*(len(graph)//3)]
    degree=Counter()
    edge,quotient,typed_shift=Counter(),Counter(),Counter()
    for x,y,z in zip(graph[::3],graph[1::3],graph[2::3],strict=True):
        u,v=int(x),int(y)
        d=z.translate(str.maketrans('+-','-+'))
        edge[min((u,v,z),(v,u,d))]+=1
        quotient[tuple(sorted((u,v)))]+=1
        typed_shift[tuple(sorted((species[u],species[v]))),sum(c!='o' for c in z)]+=1
        degree[u]+=1
        degree[v]+=1
    return dict(edge=edge,quotient=quotient,typed_shift=typed_shift,
                typed_degree=Counter((s,degree[j]) for j,s in enumerate(species)))


def match(a,b):
    total=(a|b).total()
    return (a&b).total()/total if total else 0.


def choose(observed,previous,signal):
    name,threshold,stable=SIGNALS[signal]
    selections={}
    for lane,info in observed.items():
        for anchor,anchor_info in observed.items():
            if anchor>=lane:
                continue
            j=match(info[name],anchor_info[name])
            if j<threshold:
                continue
            if stable and (lane not in previous or anchor not in previous
                           or match(previous[lane][name],previous[anchor][name])<threshold):
                continue
            prior=selections.get(lane)
            if prior is None or j>prior[1]:
                selections[lane]=(anchor,j)
    return selections
