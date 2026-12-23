"""Normalize lattice representatives and signed axis changes at fixed site labels."""
from itertools import permutations, product

TRANSFORMS=tuple(product(permutations(range(3)),product((-1,1),repeat=3)))


def neg(v):
    return tuple(-x for x in v)


def normalized(edges):
    incidence={}
    for a,b,w in edges:
        incidence.setdefault(a,[]).append((b,w))
        incidence.setdefault(b,[]).append((a,neg(w)))
    origins={}
    for root in sorted(incidence):
        if root in origins:
            continue
        origins[root]=(0,0,0)
        stack=[root]
        while stack:
            a=stack.pop()
            for b,w in sorted(incidence[a]):
                if b not in origins:
                    origins[b]=tuple(x+y for x,y in zip(origins[a],w,strict=True))
                    stack.append(b)
    result=[]
    for a,b,w in edges:
        v=tuple(wi+x-y for wi,x,y in zip(w,origins[a],origins[b],strict=True))
        result.append((a,b,min(v,neg(v)) if a==b else v))
    return tuple(sorted(result))


def canonical(key):
    header,edges=key
    images=(normalized([(a,b,tuple(w[k]*s for k,s in zip(axes,sign,strict=True)))
                        for a,b,w in edges]) for axes,sign in TRANSFORMS)
    return header,min(images)


if __name__=="__main__":
    from random import Random

    rng=Random(26410645)
    for _ in range(100):
        edge=[]
        for _ in range(18):
            a,b=sorted(rng.choices(range(5),k=2))
            edge.append((a,b,tuple(rng.choices((-1,0,1),k=3))))
        shift=[tuple(rng.randint(-4,4) for _ in range(3)) for _ in range(5)]
        axis,sign=rng.choice(TRANSFORMS)
        test=[]
        for a,b,v in edge:
            g=tuple(v[i]+shift[b][i]-shift[a][i] for i in range(3))
            test.append((a,b,tuple(g[i]*s for i,s in zip(axis,sign,strict=True))))
        rng.shuffle(test)
        assert canonical((("header",),edge))==canonical((("header",),test))
    print("100 gauge and axis invariance checks passed")
