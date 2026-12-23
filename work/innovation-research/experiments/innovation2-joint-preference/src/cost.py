"""Estimate B3 processor work from a decoded periodic edge list."""
from collections import Counter
from math import log1p


def features(key):
    if len(key)!=2 or not isinstance(key[1],tuple):
        return (1.,0.,0.,0.,0.,0.,0.,0.)
    _,edges=key
    degree=Counter()
    for a,b,v in edges:
        degree[a]+=1
        degree[b]+=1
    n,m=len(degree),len(edges)
    pairs=len({(a,b) for a,b,_ in edges})
    return (1.,log1p(n),log1p(m),log1p(max(m-n+1,0)),log1p(max(degree.values(),default=0)),
        pairs/max(1,m),sum(a==b for a,b,_ in edges)/max(1,m),
        sum(any(v) for _,_,v in edges)/max(1,m))


def predict(key, coefficients):
    return sum(x*y for x,y in zip(features(key),coefficients,strict=True))
