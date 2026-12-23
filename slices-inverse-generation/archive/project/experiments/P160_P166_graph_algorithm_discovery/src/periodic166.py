"""Exact fixed-quotient voltage graphs, certified classification, and bounded controls."""
from collections import Counter, defaultdict
from itertools import permutations, product
from math import factorial, prod
from time import perf_counter
import random

from core166 import *
from voltage_graph import Graph, equivalent, centroid_normal_form, coordinates, row_lattice, independent, neg, add, sub

def parse(words):
    from codecs153 import C2
    words=words.split() if isinstance(words,str) else words
    first=next(i for i,t in enumerate(words) if t in C2.elements)
    i=first
    while i<len(words) and words[i] in C2.elements:
        i+=1
    symbols=tuple(words[first:i])
    end=len(words)-int(words[-1]=="<")
    if not symbols or (end-i)%3 or end==i:
        raise ValueError("incomplete edge")
    edges=[]
    for j in range(i,end,3):
        a,b,t=words[j:j+3]
        u,v=int(a),int(b)
        if not (0<=u<len(symbols) and 0<=v<len(symbols)) or len(t)!=3 or any(k not in "-o+" for k in t):
            raise ValueError("invalid periodic edge")
        edges.append((u,v,tuple("-o+".index(k)-1 for k in t)))
    return tuple(words[:first]), symbols, edges, i

def stable_cell_partition(graph):
    c=list(graph.symbols)
    def compress(x):
        ids={key:i for i,key in enumerate(sorted(set(x)))}
        return [ids[key] for key in x]
    c=compress(c)
    while True:
        u=compress([(c[i],tuple(sorted((c[j],int(k["m"])) for j,k in graph.skeleton[i].items())))
                    for i in range(len(c))])
        if c==u:
            break
        assert len(set(u))>len(set(c))
        c=u
    return tuple(tuple(i for i,a in enumerate(c) if a==j) for j in sorted(set(c)))

class LimitReached(Exception):
    pass

def periodic_key(graph, cap=4000):
    """Canonical tuple with a proof-bound work cap. UNKNOWN is returned as None."""
    c=stable_cell_partition(graph)
    if prod(factorial(len(x)) for x in c)>cap:
        return None
    best=None
    work=0
    for v in product(*(list(permutations(k)) for k in c)):
        p=graph.relabel(tuple(u for g in v for u in g))
        forms=centroid_normal_form(p)
        pairs=sorted(forms,key=lambda ij:(len(forms[ij]),ij[0]==ij[1],ij))
        def bases(B):
            for u,v in pairs:
                g=forms[u,v]
                choices=sorted({a for j in g for a in ((j,neg(j)) if u==v else (j,)) if independent(B,a)})
                if not choices:
                    continue
                for k in choices:
                    yield from bases((*B,k))
                return
            yield B
        for normalize in bases(()) if forms else [()]:
            work+=1
            if work>cap:
                return None
            d,trans=coordinates(forms,normalize) if normalize else (1,forms)
            rep=[]
            for (u,v), vals in sorted(trans.items()):
                if u==v:
                    vals=[min(q,neg(q)) for q in vals]
                rep.append((u,v,tuple(sorted(vals))))
            key=(p.symbols,len(normalize),row_lattice(normalize) if normalize else (),d,tuple(rep))
            # coordinates returns a common denominator. Divide its gcd to remove any optional scale.
            from math import gcd
            h=gcd(d,*(k for _,_,vals in rep for vv in vals for k in vv))
            if h>1:
                key=(*key[:3],d//h,tuple((u,v,tuple(tuple(i//h for i in j) for j in vv)) for u,v,vv in rep))
            best=key if best is None or key<best else best
    return best

def transform(g, rng):
    s=list(range(len(g.symbols)));rng.shuffle(s)
    n=g.relabel(s)
    chart=[tuple(rng.randrange(-3,4) for _ in range(3)) for _ in n.symbols]
    def change(t):
        return (t[1], t[0]+t[2], -t[2])
    a=[(i,j,sub(add(change(t),chart[i]),chart[j])) for i,j,t in n.edges]
    a=[(j,i,neg(v)) if rng.randrange(2) else (i,j,v) for i,j,v in a]
    rng.shuffle(a)
    return Graph.from_edges(n.symbols,a)

def toy_space():
    """Fixed three-node colored voltage universe closed under its declared group."""
    symbols=("A","A","B")
    space=tuple(sorted((i,j,t) for i,j in ((0,1),(0,2),(1,2),(0,0),(1,1),(2,2))
                      for t in ((0,0,0),(1,0,0),(-1,0,0)) if i!=j or t==(-1,0,0)))
    def family(edges):
        g=Graph.from_edges(symbols,edges)
        return [tuple(sorted((p[i],p[j],t) if p[i]<=p[j] else (p[j],p[i],neg(t)) for i,j,t in g.edges))
                for p in ((0,1,2),(1,0,2))]
    def marked(edges,part=None):
        images=family(edges)
        if part is None:
            return min(images)
        i,j,t=part
        change=(1-i if i<2 else i,1-j if j<2 else j,t)
        if change[0]>change[1]:
            a,b,v=change;change=b,a,neg(v)
        return min(zip(images,(part,change)))
    all_sets={():{()}}
    aug={()}
    metrics=[]
    for n in range(1,6):
        brute=set()
        for old in all_sets[n-1] if n>1 else {()}:
            for e in space:
                if e not in old:
                    brute.add(tuple(sorted((*old,e))))
        all_sets[n]=brute
        nxt=set()
        attempts=0
        repairs=0
        for old in sorted(aug):
            sibling=set()
            for e in space:
                if e in old:
                    continue
                child=tuple(sorted((*old,e)))
                attempts+=1
                best=min(marked(child,x) for x in child)
                if marked(child,e)!=best:
                    repairs+=1
                    continue
                key=marked(child)
                if key in sibling:
                    continue
                assert key not in nxt
                sibling.add(key);nxt.add(key)
        assert nxt=={marked(g) for g in brute}
        aug=nxt
        metrics.append(dict(edges=n,labeled=len(brute),classes=len(aug),extension_attempts=attempts,
                            noncanonical_parents=repairs,false_prune=0))
    return metrics

def trials(gauge_path):
    rng=random.Random(16611)
    with gzip.open(gauge_path,"rt") as f:
        gg=[json.loads(l) for l in f]
    records=[]
    for r in gg:
        sym,e=r["raw"].split(),r.get("raw_edges")
        _,sym,e,_=parse(r["raw"])
        one=Graph.from_edges(sym,e)
        orig=periodic_key(one)
        for k in range(3):
            other=transform(one,rng)
            p=periodic_key(other)
            ref=equivalent(one,other).verdict
            if orig is not None and p is not None and orig!=p:
                raise AssertionError(("false split",r["id"],k))
            records.append(dict(id=r["id"],transform=k+1,expected="EQUAL",oracle=ref,
                                tested=orig is not None and p is not None,canonical=(orig==p if orig is not None and p is not None else "")))
    bad=[(Graph.from_edges(("C",),[(0,0,(1,0,0))]),Graph.from_edges(("C",),[(0,0,(2,0,0))])),
         (Graph.from_edges(("C","O"),[(0,1,(0,0,0)),(0,1,(1,0,0))]),Graph.from_edges(("C","O"),[(0,1,(0,0,0)),(0,1,(2,0,0))])),
         (Graph.from_edges(("C",),[(0,0,(1,0,0))]),Graph.from_edges(("N",),[(0,0,(1,0,0))]))]
    for i,(a,b) in enumerate(bad):
        verdict=equivalent(a,b).verdict
        assert verdict=="DIFFERENT" and periodic_key(a)!=periodic_key(b)
        records.append(dict(id=f"neg_{i}",expected="DIFFERENT",oracle=verdict,tested=True,canonical=False))
    return records
