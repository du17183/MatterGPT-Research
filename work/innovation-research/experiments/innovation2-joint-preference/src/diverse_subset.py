"""Compare all three-slot subsets with a periodic-edge multiset dissimilarity."""
from collections import Counter
from itertools import combinations

from canonical_voltage import canonical


def dissimilarity(a,b):
    union=sum((a|b).values())
    return 1-sum((a&b).values())/union if union else 0.


def select(evaluated, rows, size):
    ids=[i for i,_,_,_,_ in evaluated]
    keys={}
    hist={}
    valid=[]
    topology=[]
    for i,key,components,rank,qualifies in evaluated:
        native=rows[i]["native_parse"]
        valid.append(native)
        topology.append(qualifies)
        if native and components:
            keys[i]=canonical(key)
            hist[i]=Counter(keys[i][1])
        else:
            keys[i]=key
            hist[i]=Counter()
    distances={(i,j):dissimilarity(hist[i],hist[j]) for i,j in combinations(ids,2)
                 if topology[i] and topology[j]}
    def score(subset):
        return (sum(topology[k] for k in subset),sum(valid[k] for k in subset),
                len({keys[k] for k in subset if valid[k]}),
                sum(distances.get((i,j),0.) for i,j in combinations(subset,2)),
                tuple(-k for k in subset))
    return list(max(combinations(ids,size),key=score))
