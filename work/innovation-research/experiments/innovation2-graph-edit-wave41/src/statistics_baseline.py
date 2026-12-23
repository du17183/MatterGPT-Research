"""Frozen simple baselines trained only on the W41 training split."""
from collections import Counter
from random import Random

from periodic import allowed_edge


class Frequency:
    def __init__(self):
        self.exact=Counter()
        self.chemistry=Counter()
        self.translation=Counter()

    def update(self,nodes,edge):
        a,b,t=edge
        self.exact[len(nodes),a,b,t]+=1
        self.chemistry[nodes[a],nodes[b],a==b,t]+=1
        self.translation[t]+=1

    def score(self,nodes,edge):
        a,b,t=edge
        return (self.exact[len(nodes),a,b,t]+.2*self.chemistry[nodes[a],nodes[b],a==b,t]
                +.001*self.translation[t])

    def ranked(self,nodes,forbidden=(),k=1):
        blocked=set(forbidden)
        edges=catalog(len(nodes),blocked)
        return sorted(edges,key=lambda e:(-self.score(nodes,e),e))[:k]


def catalog(n,blocked=()):
    return [(a,b,t) for a in range(n) for b in range(a,n) for t in range(27)
            if allowed_edge(a,b,t) and (a,b,t) not in blocked]


def random_edge(n,seed,forbidden=()):
    return Random(seed).choice(catalog(n,forbidden))
