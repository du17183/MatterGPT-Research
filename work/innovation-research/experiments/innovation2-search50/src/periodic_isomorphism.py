"""Signed-axis periodic graph equivalence with element colours and vertex gauges."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import permutations, product
import json
from pathlib import Path
from time import perf_counter

import networkx as nx
import numpy as np

from graph_and_decode_probes import graph, write


def connect(edges,axis,sign,mapping):
    groups=defaultdict(list)
    for u,v,z in edges:
        i,j=mapping[u],mapping[v]
        t=tuple(sign[q]*z[axis[q]] for q in range(3))
        if i>j:
            i,j=j,i
            t=tuple(-w for w in t)
        if i==j:
            t=min(t,tuple(-w for w in t))
        groups[i,j].append(t)
    return {ij:sorted(z) for ij,z in groups.items()}


def coloured(elements,edges):
    g=nx.Graph()
    g.add_nodes_from((i,{"element":v}) for i,v in enumerate(elements))
    for (u,v),n in Counter((min(u,v),max(u,v)) for u,v,_ in edges).items():
        g.add_edge(u,v,parallel=n)
    return g


def consistent(groups,reference):
    bonds=defaultdict(list)
    for ij,orig in groups.items():
        u,v=ij
        target=reference[ij]
        d=tuple(b-a for a,b in zip(orig[0],target[0]))
        if any(tuple(a+x for a,x in zip(vec,d))!=goal for vec,goal in zip(orig,target,strict=True)):
            return False
        bonds[u].append((v,d))
        bonds[v].append((u,tuple(-x for x in d)))
    lifts={}
    for root in bonds:
        if root in lifts:
            continue
        lifts[root]=(0,0,0)
        stack=[root]
        while stack:
            u=stack.pop()
            for v,d in bonds[u]:
                val=tuple(a+b for a,b in zip(lifts[u],d))
                if v in lifts:
                    if lifts[v]!=val:
                        return False
                else:
                    lifts[v]=val
                    stack.append(v)
    return True


def match(x,y,max_permutations=128):
    xel,xed=x
    yel,yed=y
    a,b=coloured(xel,xed),coloured(yel,yed)
    just_graph=nx.algorithms.isomorphism.GraphMatcher(a,b,node_match=lambda p,q:p["element"]==q["element"],
                                               edge_match=lambda p,q:p["parallel"]==q["parallel"])
    target=connect(yed,(0,1,2),(1,1,1),range(len(yel)))
    simplified=False
    for i, mapping in enumerate(just_graph.isomorphisms_iter()):
        if i>=max_permutations:
            return simplified,'INCONCLUSIVE_VERTEX_BUDGET'
        simplified=True
        for axes,sign in product(permutations(range(3)),product((-1,1),repeat=3)):
            groups=connect(xed,axes,sign,mapping)
            if consistent(groups,target):
                return simplified,'MATCH'
    return simplified,'NO_MATCH'


def read_slices(text):
    words=text.split()
    j,edges=graph(words)
    elements=[v for v in words[:j] if v[0].isupper() and len(v)<=2]
    if len(elements)!=max(max(u,v) for u,v,_ in edges)+1:
        raise ValueError('element and graph counts disagree')
    return elements,edges


def equivalent(x,rng):
    elements,raw=x
    n=len(elements)
    permutation=rng.permutation(n)
    gauge=rng.integers(-1,2,size=(n,3))
    axes=rng.permutation(3)
    signs=rng.choice([-1,1],size=3)
    new_elem=[elements[i] for i in np.argsort(permutation)]
    new=[]
    for u,v,z in raw:
        i,j=permutation[u],permutation[v]
        t=np.asarray(z)[axes]*signs+gauge[j]-gauge[i]
        new.append((int(i),int(j),tuple(int(p) for p in t)))
    return new_elem,new


def main():
    p=ArgumentParser()
    p.add_argument('pools',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    a.output.mkdir(parents=True)
    rng=np.random.default_rng(48096511)
    audits=[]
    for p in sorted(a.pools.glob('pool_*.json')):
        requests=[r for r in json.loads(p.read_bytes())['requests'] if r['native_parse']][:5]
        for j,r in enumerate(requests):
            raw=read_slices(r['slices'])
            pairs=[('relabelling_wrap_axis',equivalent(raw,rng))]
            if j:
                pairs.append(('previous_draw',read_slices(requests[j-1]['slices'])))
            for name,variant in pairs:
                start=perf_counter()
                possible,decision=match(raw,variant)
                audits.append(dict(case=r['request_id'],test=name,quotient_match=possible,periodic_match=decision,
                                    seconds=perf_counter()-start))
    write(a.output/'034_periodic_match.csv',audits)
    (a.output/'scope.json').write_text(json.dumps(dict(axes='48 sign/permutation transformations of crystallographic axes',
        gauges='integer vertex translations; exact path consistency on all parallel voltage edges',
        max_isomorphisms=128,domain='same unit-cell atom set; shear and supercell equivalence excluded',
        label='element-labelled graph relation, distinct from relaxed CIF novelty'),indent=2)+'\n')


if __name__=='__main__':
    main()
