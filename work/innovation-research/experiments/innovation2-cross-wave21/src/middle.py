"""Online frontier collisions and small-prime winding certificates for periodic graphs."""
from collections import Counter,defaultdict
from dataclasses import dataclass
from itertools import product

TRITS='-o+'
CHECKPOINTS=(40,64,88,112)
FRACTIONS=(.10,.20,.35,.50,.75)
MODES={
 'collision40':((40,),True,()),
 'collision64':((64,),True,()),
 'collision_middle':((40,64,88),True,()),
 'collision_late':((64,88,112),True,()),
 'rank2_middle':((40,64,88),False,(2,)),
 'rank23_middle':((40,64,88),False,(2,3)),
 'rank23_late':((64,88,112),False,(2,3)),
 'joint_middle':((40,64,88),True,(2,3)),
 'joint_late':((64,88,112),True,(2,3)),
 'joint_sparse':((40,88),True,(2,3)),
}
POLICIES=tuple(product(MODES,FRACTIONS))


def plus(a,b):
    return tuple(x+y for x,y in zip(a,b,strict=True))


def minus(a,b):
    return tuple(x-y for x,y in zip(a,b,strict=True))


def image(label):
    return tuple(TRITS.index(x)-1 for x in label)


def edge(a,b,offset):
    return min((a,b,offset),(b,a,tuple(-v for v in offset)))


def basis(vectors,prime):
    pivots={}
    for vector in vectors:
        value=tuple(x%prime for x in vector)
        for i,old in sorted(pivots.items()):
            value=tuple((a-value[i]*b)%prime for a,b in zip(value,old,strict=True))
        pivot=next((j for j,v in enumerate(value) if v),None)
        if pivot is not None:
            q=pow(value[pivot],-1,prime)
            pivots[pivot]=tuple(x*q%prime for x in value)
    return pivots


def adds(vector,pivots,prime):
    if len(pivots)==3:
        return False
    value=tuple(x%prime for x in vector)
    for i,old in sorted(pivots.items()):
        value=tuple((a-value[i]*b)%prime for a,b in zip(value,old,strict=True))
    return any(value)


@dataclass
class Frontier:
    key:tuple
    source:int
    target:int
    displacement:tuple|None
    ranks:dict

    def edge(self,label):
        return edge(self.source,self.target,image(label))

    def increase(self,label,primes):
        if self.displacement is None:
            return 0
        winding=minus(image(label),self.displacement)
        return sum(adds(winding,self.ranks[p],p) for p in primes)


def frontier(words,n):
    cut=next(i for i,x in enumerate(words) if x.isdecimal())
    tail=words[cut:]
    assert len(tail)%3==2
    a,b=map(int,tail[-2:])
    previous=[(int(u),int(v),image(d)) for u,v,d in zip(tail[:-2:3],tail[1:-2:3],tail[2:-2:3],strict=True)]
    adj=[[] for _ in range(n)]
    for u,v,d in previous:
        adj[u].append((v,d))
        adj[v].append((u,tuple(-x for x in d)))
    origins={}
    offset={}
    for root in range(n):
        if root in origins:
            continue
        stack=[root]
        origins[root]=root
        offset[root]=(0,0,0)
        while stack:
            u=stack.pop()
            for v,d in adj[u]:
                if v not in origins:
                    origins[v]=root
                    offset[v]=plus(offset[u],d)
                    stack.append(v)
    cycles=[minus(plus(offset[u],d),offset[v]) for u,v,d in previous]
    return Frontier(tuple(sorted(edge(u,v,d) for u,v,d in previous)),a,b,
                    minus(offset[b],offset[a]) if origins[a]==origins[b] else None,
                    {p:basis(cycles,p) for p in (2,3)})


def choose(frontiers,probabilities,labels,standard,mode,ratio):
    _,collision,primes=MODES[mode]
    groups=defaultdict(list)
    for lane,f in frontiers.items():
        groups[f.key,tuple(sorted((f.source,f.target)))].append(lane)
    selected={}
    for lanes in groups.values():
        occupied=Counter(frontiers[i].edge(labels[standard[i]]) for i in lanes)
        protected={}
        for i in lanes:
            f=frontiers[i]
            draw=standard[i]
            current=f.edge(labels[draw])
            protected.setdefault(current,i)
        for i in lanes:
            f=frontiers[i]
            draw=standard[i]
            current=f.edge(labels[draw])
            collided=collision and occupied[current]>1 and protected[current]!=i
            benefit=f.increase(labels[draw],primes)
            # Do not repair a high-rank lane. The occupied set is updated
            # immediately and an anchor is reserved for every imminent edge.
            best=None
            for j,p in probabilities[i].items():
                if j==draw or p<ratio*probabilities[i][draw]:
                    continue
                other=f.edge(labels[j])
                gain=f.increase(labels[j],primes)-benefit
                if gain<0 or (gain==0 and not (collided and occupied[other]==0)):
                    continue
                if collision and occupied[other]>0:
                    continue
                score=(gain,int(occupied[other]==0),p,-j)
                if best is None or score>best[0]:
                    best=score,j,gain
            if best:
                _,j,gain=best
                occupied[current]-=1
                occupied[f.edge(labels[j])]+=1
                selected[i]=(j,gain,int(collided))
    return selected
