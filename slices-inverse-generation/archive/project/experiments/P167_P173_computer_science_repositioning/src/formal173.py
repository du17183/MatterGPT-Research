"""Formal diagnostics for exact winding certificates and the frozen C2 language."""
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, replace
from functools import lru_cache
from itertools import product
from time import perf_counter
import sys
import numpy as np
import sympy as sp
from sympy.matrices.normalforms import hermite_normal_form
from core173 import *
from periodic166 import parse,Graph
from codecs153 import C2,TOKENS,WINDOW
from mask30 import Masks,Prefix,lower_bound
from voltage_graph import row_lattice
from constraints import normalized

ZERO=(0,0,0)

def add(x,y):
    return tuple(a+b for a,b in zip(x,y))

def sub(x,y):
    return tuple(a-b for a,b in zip(x,y))

def wind(n,edges):
    adjacency=[[] for _ in range(n)]
    for u,v,t in edges:
        adjacency[u].append((v,t))
        adjacency[v].append((u,tuple(-x for x in t)))
    potential=[None]*n
    for u in range(n):
        if potential[u] is not None:
            continue
        potential[u]=ZERO
        stack=[u]
        while stack:
            a=stack.pop()
            for b,t in adjacency[a]:
                if potential[b] is None:
                    potential[b]=add(potential[a],t)
                    stack.append(b)
    return [sub(add(t,potential[u]),potential[v]) for u,v,t in edges]


def ext_gcd(a,b):
    if b==0:
        return abs(a),(1 if a>=0 else -1),0
    g,x,y=ext_gcd(b,a%b)
    return g,y,x-a//b*y


def col_hnf(v):
    """Bezout column reductions, carrying original integer coefficients."""
    m=len(v)
    columns=[list(t) for t in v]
    transform=[[int(i==j) for i in range(m)] for j in range(m)]
    k=m
    for i in reversed(range(3)):
        if not k:
            break
        k-=1
        for j in range(k-1,-1,-1):
            if columns[j][i]==0:
                continue
            g,x,y=ext_gcd(columns[k][i],columns[j][i])
            q=columns[k][i]//g
            p=columns[j][i]//g
            for a in (columns,transform):
                ak,aj=a[k],a[j]
                a[k]=[x*u+y*w for u,w in zip(ak,aj)]
                a[j]=[-p*u+q*w for u,w in zip(ak,aj)]
        pivot=columns[k][i]
        if pivot==0:
            k+=1
            continue
        if pivot<0:
            columns[k]=[-q for q in columns[k]]
            transform[k]=[-q for q in transform[k]]
            pivot=-pivot
        for j in range(k+1,m):
            d=columns[j][i]//pivot
            if d:
                for a in (columns,transform):
                    a[j]=[v-d*w for v,w in zip(a[j],a[k])]
    return tuple(tuple(q) for q in columns[k:]),tuple(tuple(q) for q in transform[k:])


def certificate(v):
    return col_hnf(v)


def good_basis(b):
    pivots=[max((i for i,k in enumerate(e) if k),default=-1) for e in b]
    if -1 in pivots or any(i>=j for i,j in zip(pivots,pivots[1:])):
        return None
    for j,(p,e) in enumerate(zip(pivots,b)):
        if e[p]<=0 or any(not 0<=x[p]<e[p] for x in b[j+1:]):
            return None
    return pivots


def verify(v,cert):
    b,k=cert
    pivots=good_basis(b)
    if pivots is None or len(k)!=len(b) or any(len(w)!=len(v) for w in k):
        return False
    for e,w in zip(b,k):
        if e!=tuple(sum(a*t[i] for a,t in zip(w,v)) for i in range(3)):
            return False
    for t in v:
        vec=list(t)
        for e,i in zip(reversed(b),reversed(pivots)):
            q,r=divmod(vec[i],e[i])
            if r:
                return False
            vec=[x-q*y for x,y in zip(vec,e)]
        if any(vec):
            return False
    return True


def certifiable():
    rng=np.random.default_rng(17301)
    inputs=[]
    for x in range(96):
        size=x%8
        inputs.append([tuple(map(int,t)) for t in rng.integers(-6,7,(size,3))])
    _,val=training_rows()
    rows=[]
    for r in val[:160]:
        _,s,e,_=parse([TOKENS[x] for x in r["tokens"]])
        v=wind(len(s),e)
        inputs.append(v)
        t=perf_counter(); b,k=certificate(v); gen=perf_counter()-t
        t=perf_counter(); passed=verify(v,(b,k)); check=perf_counter()-t
        t=perf_counter(); m=hermite_normal_form(sp.Matrix(v).T); native=perf_counter()-t
        # Frozen P10 exact subgroup implementation uses the same HNF canonical convention.
        assert tuple(tuple(int(q) for q in m[:,i]) for i in range(m.cols))==b
        assert tuple(zip(*row_lattice(tuple(zip(*v)))))==b
        assert passed
        bad=witness=False
        if b:
            corrupt=[list(q) for q in k]
            j=next(i for i,t in enumerate(v) if any(t))
            corrupt[0][j]+=1
            bad=not verify(v,(b,corrupt))
            witness=not verify(v,(b[:-1],k[:-1]))
            assert bad and witness
        rows.append(dict(id=r["id"],edges=len(v),rank=len(b),certificate_bytes=len(str((b,k)).encode()),
            construct_us=gen*1e6,verify_us=check*1e6,exact_hnf_us=native*1e6,
            exact_match=passed,mutated_coefficient_rejected=bad,missing_generator_rejected=witness))
    for v in inputs[:96]:
        b,k=certificate(v)
        assert verify(v,(b,k))
        if v:
            m=hermite_normal_form(sp.Matrix(v).T)
            assert tuple(tuple(int(q) for q in m[:,i]) for i in range(m.cols))==b
    table(F/"F01_Certificate_Per_Graph.csv",rows)
    return dict(real=len(rows),synthetic=96,mutations=2*sum(bool(r["rank"]) for r in rows),
        geomean_rank=float(np.mean([r["rank"] for r in rows])),median_bytes=float(np.median([r["certificate_bytes"] for r in rows])),
        metrics={k:sum(z[k] for z in rows)/1e6 for k in ("construct_us","verify_us","exact_hnf_us")})


def native_conditions(s,e):
    edges={normalized(i,j,"".join("-o+"[q+1] for q in t)) for i,j,t in e}
    g=Graph.from_edges(s,e)
    comp=len(g.skeleton)
    unseen=set(range(len(s)))
    c=0
    while unseen:
        q=[unseen.pop()]
        c+=1
        for i in q:
            add_nodes=set(g.skeleton[i]).intersection(unseen)
            q.extend(sorted(add_nodes))
            unseen.difference_update(add_nodes)
    a,b,d=({i for i,(_,_,v) in enumerate(sorted(edges)) if v[k]!="o"} for k in range(3))
    reasons=[]
    if len(edges)-comp+c<3:
        reasons.append("native_cycle_count")
    if not all((a,b,d)):
        reasons.append("axes_missing")
    if not (b-a if len(b)>=len(a) else a-b):
        reasons.append("axis01_shape")
    if not ((a|b)-d if len(a)+len(b)>=len(d) else d-(a|b)):
        reasons.append("axis2_shape")
    return reasons

def refine():
    out=[]
    summaries={}
    for name in ("P115_C2_MLE","P116_C2"):
        raw,groups=cohort(name)
        summaries[name]=Counter()
        w=summaries[name]
        for p in groups:
            for x in p["rows"]:
                r=raw[x["id"]]
                w["requests"]+=1
                log=dict(cohort=name,record_id=x["id"],geometry=x["geometry_status"],native=x["native"])
                if not r["slices"]:
                    w["no_readable_terminal"]+=1
                    out.append(log|dict(test="NO_TERMINAL"))
                    continue
                _,s,e,_=parse(r["slices"])
                reasons=native_conditions(s,e)
                w["native_failed_readable"]+=not x["native"]
                w["caught"]+=bool(reasons) and not x["native"]
                w["contradiction"]+=bool(reasons) and x["native"]
                w["late_axis_distinct"]+=bool(reasons) and not x["native"] and any(q.startswith("axis") for q in reasons)
                out.append(log|dict(test="SEPARATED" if reasons else "NO_WITNESS",reasons="|".join(reasons),n=len(s),edges=len(e)))
    table(F/"F02_Terminal_Refinement_Replay.csv",out)
    return summaries


@dataclass(frozen=True)
class Abstract:
    phase:str="header"
    n:int=0
    c:int=0
    u:int|None=None
    v:int|None=None
    header:str=""

    @classmethod
    def of(cls,s):
        p=s.phase
        return cls(p,s.n if p not in ("header","ended","unknown") else 0,
                   s.coverage_bits if p not in ("header","ended","unknown") else 0,
                   s.u if p in ("second","image") else None,s.v if p=="image" else None,
                   s.header if p=="header" else "")

    def step(self,word):
        p=self.phase
        if word=="<":
            return Abstract("ended")
        if p=="header":
            if word in C2.elements:
                return Abstract("atoms",1,0)
            return replace(self,header=self.header+word)
        if p=="atoms" and word in C2.elements:
            return replace(self,n=self.n+1)
        if p in ("atoms","edge"):
            return Abstract("second",self.n,self.c,int(word))
        if p=="second":
            return Abstract("image",self.n,self.c,self.u,int(word))
        if p=="image":
            return Abstract("edge",self.n,self.c|(1<<self.u)|(1<<self.v))
        raise ValueError(word)


class CompiledMasks(Masks):
    """Partition selected endpoint IDs once using integer bit operations."""
    def cutoffs(self,key):
        p=key[0]
        if p in ("header","ended","unknown"):
            return super().cutoffs(key)
        _,n,c,u,v=key
        missing=n-c.bit_count()
        rest=(1<<n)-1
        uncovered=rest^c
        by=defaultdict(list)
        if p=="atoms" and n<len(self.index_ids):
            by[1+lower_bound(missing+1)].extend(self.atom_ids)
        if p in ("atoms","edge","second"):
            absent=uncovered
            if p=="second":
                n_u=(uncovered>>u)&1
                absent&=~(1<<u)
                floor=missing-n_u
                lead=2
            else:
                floor=missing-1
                lead=3
            a,b=lead+lower_bound(floor),lead+lower_bound(floor-1)
            choices=self.index_ids[:n]
            if a==b:
                by[a].extend(choices)
            else:
                by[a].extend(token for i,token in enumerate(choices) if not (absent>>i)&1)
                by[b].extend(token for i,token in enumerate(choices) if (absent>>i)&1)
            if p=="edge" and not missing:
                by[0].append(self.eos)
        elif p=="image":
            by[1+lower_bound(missing-(((1<<u)|(1<<v))&uncovered).bit_count())].extend(self.edge_ids)
        return tuple((k,tuple(vs)) for k,vs in sorted(by.items()))


def state_mask(m,s,b):
    if s.phase=="header":
        key=(s.phase,s.header)
    elif s.phase in ("ended","unknown"):
        key=(s.phase,)
    else:
        key=(s.phase,s.n,s.c,s.u,s.v)
    return tuple(x for lower,words in m.cutoffs(key) if lower<=b for x in words)


def abstractions():
    _,val=training_rows()
    orig=Masks(C2)
    comp=CompiledMasks(C2)
    real=Counter()
    distinct=defaultdict(set)
    src=[]
    for ix,r in enumerate(val[:192]):
        seq=r["tokens"]
        p=Prefix(C2)
        for i,x in enumerate(seq):
            b=WINDOW-i
            candidates=orig.allowed_ids(p,b)
            a=Abstract.of(p)
            assert candidates==comp.allowed_ids(p,b)==state_mask(comp,a,b)
            if ix<80:
                real["prefix"]+=1
                full=a.step(TOKENS[x])
                for tok in candidates:
                    if p.phase=="ended":
                        continue
                    # Exhaust the one-step diagram on selected prefix rows.
                    alt=Prefix(C2)
                    alt.phase,alt.header,alt.n=p.phase,p.header,p.n
                    alt.u,alt.v,alt.coverage_bits=p.u,p.v,p.coverage_bits
                    alt.covered=p.covered.copy()
                    alt.append(TOKENS[tok])
                    assert a.step(TOKENS[tok])==Abstract.of(alt)
                    real["successor_edges"]+=1
                distinct[(a,b)].add(tuple(p.words))
            src.append((r["id"],i,x,p.phase))
            p.append(TOKENS[x])
            if ix<80:
                assert full==Abstract.of(p)
    finite=set()
    states={(Abstract(),11)}
    allowed_words={C2.stoi[x] for x in ("C","O","0","1","2","ooo","+oo","<") if x in C2.stoi}
    for budget in reversed(range(12)):
        for a,b in list(states):
            if b!=budget or a.n>3:
                continue
            assert state_mask(orig,a,b)==state_mask(comp,a,b)
            finite.add((a,b))
            if b>0:
                for t in set(state_mask(comp,a,b))&allowed_words:
                    z=a.step(TOKENS[t])
                    if z.n<=3:
                        states.add((z,b-1))
    @lru_cache(None)
    def language(a,b):
        if not b or a.phase=="ended":
            return (a.phase=="ended",)
        legal=set(state_mask(comp,a,b))&allowed_words
        return (False,tuple((x,language(a.step(TOKENS[x]),b-1)) for x in sorted(legal)
                            if a.step(TOKENS[x]).n<=3))
    classes={language(a,b) for a,b in finite}
    # A native-failure witness with identical exact remaining slot and C2 right-language.
    x="C C 0 1 ooo 0 1 +oo 0 1 o+o 0 1 oo+"
    y="C C 0 1 ooo 0 1 ooo 0 1 ooo 0 1 ooo"
    px=Prefix(C2); py=Prefix(C2)
    for w in x.split():px.append(w)
    for w in y.split():py.append(w)
    assert Abstract.of(px)==Abstract.of(py)
    wx,wy=C2.native(x),C2.native(y)
    tests=[]
    t=perf_counter()
    def walk(m):
        for row in val[:192]:
            p=Prefix(C2)
            for i,x in enumerate(row["tokens"]):
                m.allowed_ids(p,WINDOW-i)
                p.append(TOKENS[x])
    for rep in range(8):
        for cls in ((Masks,CompiledMasks) if rep%2==0 else (CompiledMasks,Masks)):
            m=cls(C2)
            s=perf_counter(); walk(m);elapsed=perf_counter()-s
            tests.append(dict(cold_replay_repeat=rep,algorithm=cls.__name__,elapsed_s=elapsed,calls=m.calls,hits=m.hits,misses=m.misses,intervals=m.saved_intervals))
    table(F/"F04_Ordered_Mask_Runtime.csv",tests)
    return dict(real=real,masked_replay_steps=len(src),same_abstract_groups=sum(len(x)>1 for x in distinct.values()),
        unique_abstract_remaining=len(distinct),unique_concrete=sum(len(x) for x in distinct.values()),finite_states=len(finite),
        finite_completion_classes=len(classes),native_counterexample=dict(same_c2=True,x=x,y=y,native_x=wx,native_y=wy),
        median_full_replay={k:float(np.median([z["elapsed_s"] for z in tests if z["algorithm"]==k])) for k in ("Masks","CompiledMasks")})


if __name__=="__main__":
    assert_cpu()
    part=sys.argv[1]
    vals={"certificate":certifiable,"refine":refine,"abstraction":abstractions}
    item=vals[part]()
    gt("formal_"+part,item)
    print(item,flush=True)
