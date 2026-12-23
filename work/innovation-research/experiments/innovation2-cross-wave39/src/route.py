from collections import Counter
from itertools import combinations

POINTS=(8,32,56)
SLOTS=(1,3,5)
THRESHOLD=.72


def activate(prefixes,cut):
    if len(prefixes)<2:
        return False
    def graph(w):
        return Counter((min(x,y),max(x,y)) for x,y,_ in zip(w[cut::3],w[cut+1::3],w[cut+2::3]))
    edges=[graph(w) for w in prefixes]
    return any((a&b).total()>=THRESHOLD*max(1,(a|b).total()) for a,b in combinations(edges,2))


def alternate(seed):
    return 9301+(seed-9301+1)%3
