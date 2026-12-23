"""Declaration representatives that preserve the physical opening atom."""
from collections import Counter
from itertools import product

METRICS=('hamming','early_hamming','runs','visual_order','tail_hamming',
         'displacement','few_displaced','first_neighbor','adjacency','frequency_order')
LANE_SETS=((5,),(3,),(3,5),(2,5),(2,3,5))
POLICIES=tuple(product(METRICS,LANE_SETS))


def candidates(species):
    n=len(species)
    identity=tuple(range(n))
    tail=identity[1:]
    proposals={}
    def add(t):
        values=tuple(species[i] for i in t)
        if values!=species:
            proposals.setdefault(values,t)
    for source in (tail,tail[::-1],
                   tuple(sorted(tail,key=lambda i:(species[i],i))),
                   tuple(sorted(tail,key=lambda i:(species[i],i),reverse=True))):
        for i in range(n-1):
            add((0,*source[i:],*source[:i]))
    for i in range(1,n-1):
        order=list(identity)
        order[i],order[i+1]=order[i+1],order[i]
        add(tuple(order))
    return list(proposals.values())


def signatures(order,species):
    words=tuple(species[i] for i in order)
    pairs=set(zip(words[:-1],words[1:],strict=True))
    return words,pairs


def layouts(metric,species,limit=3):
    identity=tuple(range(len(species)))
    n=len(species)
    choices=candidates(species)
    ordered=[]
    freq=Counter(species)
    view={p:signatures(p,species) for p in [identity,*choices]}
    def difference(p,q):
        pw,pp=view[p]
        qw,qp=view[q]
        changed=[i for i,(a,b) in enumerate(zip(pw,qw,strict=True)) if a!=b]
        if metric=='hamming':
            return len(changed)
        if metric=='early_hamming':
            return sum(1-i/n for i in changed)
        if metric=='tail_hamming':
            return sum(i/n for i in changed)
        if metric=='first_neighbor':
            return int(pw[1]!=qw[1])+len(changed)/(n+1)
        if metric=='displacement':
            return sum(abs(i-j) for i,j in zip(p,q,strict=True) if species[i]!=species[j])
        if metric=='few_displaced':
            return -len(changed)
        if metric=='adjacency':
            return len(pp^qp)
        if metric=='runs':
            return abs(sum(a==b for a,b in zip(pw,pw[1:]))-sum(a==b for a,b in zip(qw,qw[1:])))
        if metric=='frequency_order':
            return sum(abs(freq[pw[i]]-freq[qw[i]])*(1-i/n) for i in changed)
        assert metric=='visual_order'
        return sum(1/freq[pw[i]]+1/freq[qw[i]] for i in changed)
    for _ in range(min(limit,len(choices))):
        selected=max(choices,key=lambda p:(min(difference(p,q) for q in [identity,*ordered]),p))
        choices.remove(selected)
        ordered.append(selected)
    return ordered
