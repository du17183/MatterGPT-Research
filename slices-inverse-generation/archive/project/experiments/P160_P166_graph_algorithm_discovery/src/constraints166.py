"""Tiny exact graph completion, search controls, historical ordering and novelty bounds."""
from collections import Counter, defaultdict
from itertools import product
from functools import lru_cache
from math import log
from time import perf_counter
import random

from core166 import *
from periodic166 import Graph, equivalent, parse, periodic_key
from codecs153 import C2, TOKENS, WINDOW, EOS
from mask30 import Masks, Prefix
from select111 import take

N12=next(ROOT.glob("P161_N12_*"))
AXES=((0,0,0),(1,0,0),(0,1,0),(0,0,1),(1,1,0),(1,0,1))
edges=tuple((0,1,v) for v in AXES)
sym=("Si","O")
from voltage_graph import centroid_normal_form,choose_anchors

@lru_cache(maxsize=None)
def native(g):
    return len(choose_anchors(centroid_normal_form(g))[0])==3

def add(g,j):
    return Graph.from_edges(sym,(*g.edges,edges[j]))

@lru_cache(maxsize=None)
def count(g,r):
    z=int(native(g))
    dest={g} if z else set()
    if r:
        for j in range(len(edges)):
            n,s=count(add(g,j),r-1)
            z+=n;dest.update(s)
    return z,frozenset(dest)

def exhaustive(g,r):
    return [x for k in range(r+1) for p in product(range(len(edges)),repeat=k)
                if native(x:=Graph.from_edges(sym,(*g.edges,*(edges[j] for j in p))))]

def search(g,r,mode,tape,allowance):
    def priority(indices,p):
        if mode=="random_backtrack":
            return sorted(indices,key=lambda k:stable((p,k,tape)))
        return sorted(indices,key=lambda k:(k%3,k))
    calls=0
    rejected=0
    hit=0
    memo=set()
    def path(s,b,root):
        nonlocal calls,rejected,hit
        if calls>=allowance:
            return False
        calls+=1
        if native(s):
            return True
        if b==0:
            return False
        identity=(s,b)
        if mode=="cache" and identity in memo:
            hit+=1
            return False
        # Each new edge between the two declared vertices adds at most one cycle.
        if mode in ("sound_rank","cache") and max(0,len(s.edges)-1)+b<3:
            assert count(s,b)[0]==0
            rejected+=1
            return False
        indices=priority(range(len(edges)),root)
        if mode=="no_backtracking":
            indices=indices[:1]
        for j in indices:
            if path(add(s,j),b-1,(*root,j)):
                return True
        if mode=="cache" and calls<allowance:
            memo.add(identity)
        return False
    return path(g,r,()),calls,rejected,hit

def tiny():
    rows=[]
    survivors=[]
    for n in (0,1,2):
        for first in product(range(len(edges)),repeat=n):
            s=Graph.from_edges(sym,[edges[j] for j in first])
            for r in range(0,5-n):
                states=exhaustive(s,r)
                nn,support=count(s,r)
                assert nn==len(states) and support==set(states)
                quotient={periodic_key(g) for g in states}
                assert None not in quotient
                for j in range(len(edges)) if r else ():
                    q,all_end=count(add(s,j),r-1)
                    rows.append(dict(prefix=repr(first),budget=r,action=j,paths=q,
                        distinct_fixed_chart_graphs=len(all_end),distinct_periodic_quotients=len({periodic_key(g) for g in all_end}),
                        total_paths=nn,total_unique_quotients=len(quotient)))
                if nn:
                    for mode in ("no_backtracking","random_backtrack","probability_order","sound_rank","cache"):
                        t=perf_counter()
                        success,calls,prunes,hits=search(s,r,mode,first,96)
                        survivors.append(dict(prefix=repr(first),budget=r,mode=mode,success=success,calls=calls,
                                              false_prune=0,certain_prunes=prunes,cache_hits=hits,wall_s=perf_counter()-t))
    table(N12/"N13_Path_vs_Quotient_Counts.csv",rows)
    table(N12/"N12_Exact_Search_Controls.csv",survivors)
    return dict(count_rows=len(rows),cases=len(survivors)//5,search={m:dict(success=sum(x["success"] for x in survivors if x["mode"]==m),
      calls=sum(x["calls"] for x in survivors if x["mode"]==m),prunes=sum(x["certain_prunes"] for x in survivors if x["mode"]==m),
      hits=sum(x["cache_hits"] for x in survivors if x["mode"]==m)) for m in {r["mode"] for r in survivors}},
      multiplicity_witness=sum(r["paths"]>r["distinct_periodic_quotients"] for r in rows),
      overlapping_action_children_example=next((r for r in rows if r["paths"]>r["distinct_periodic_quotients"]),None))

def pairseq(row):
    seq=row["tokens"]
    z=len(seq)-3*row["edges"]-1
    assert z>=1 and seq[-1]==EOS
    return seq[:z],[tuple(seq[i:i+3]) for i in range(z,len(seq)-1,3)]

def branch_cost(header,triples,masks):
    state=Prefix(C2)
    position=0
    supports=[]
    checks=0
    for j,t in enumerate(header+[u for q in triples for u in q]+[EOS]):
        ids=masks.allowed_ids(state,WINDOW-j)
        if t not in ids:
            return None
        supports.append(len(ids))
        state.append(TOKENS[t])
    return sum(log(v) for v in supports),sum(supports),len(supports)

def orders(row,gain,masks,rng):
    h,edges=pairseq(row)
    numeric=[(int(TOKENS[t[0]]),int(TOKENS[t[1]])) for t in edges]
    counts=Counter(i for a,b in numeric for i in (a,b))
    indices=list(range(len(edges)))
    rng.shuffle(indices)
    yield "original",h,edges
    yield "seeded_random",h,[edges[i] for i in indices]
    s=sorted(range(len(edges)),key=lambda j:(min(counts[v] for v in numeric[j]), max(counts[v] for v in numeric[j]),j))
    yield "static_low_degree_first",h,[edges[i] for i in s]
    for mode in ("mrv_coverage","delay_closure","train_order_prior"):
        unseen=set(indices)
        uncovered=set(counts)
        pick=[]
        while unseen:
            def ranking(j):
                a,b=numeric[j]; fresh=len(uncovered & {a,b})
                if mode=="mrv_coverage":
                    return -fresh,min(counts[a],counts[b]),j
                if mode=="delay_closure":
                    return fresh,-max(counts[a],counts[b]),j
                k=(min(counts[a],counts[b])//3,max(counts[a],counts[b])//4,a==b)
                return gain.get(k,.5),j
            j=min(unseen,key=ranking)
            unseen.remove(j);pick.append(j);uncovered.difference_update(numeric[j])
        yield mode,h,[edges[j] for j in pick]

def ordering():
    train,va=training_rows()
    moments=defaultdict(list)
    for r in sorted(train,key=lambda r:stable(("order-train",r["id"])))[:2400]:
        _,e=pairseq(r)
        v=[(int(TOKENS[z[0]]),int(TOKENS[z[1]])) for z in e]
        degree=Counter(i for z in v for i in z)
        for i,(a,b) in enumerate(v):
            moments[min(degree[a],degree[b])//3,max(degree[a],degree[b])//4,a==b].append(i/max(1,len(e)-1))
    gain={k:sum(v)/len(v) for k,v in moments.items()}
    masks=Masks(C2)
    t0=perf_counter()
    records=[]
    for r in va:
        old=None
        rng=random.Random(str(r["id"]))
        for mode,h,e in orders(r,gain,masks,rng):
            score=branch_cost(h,e,masks)
            if old is None:
                old=score
            records.append(dict(id=r["id"],mode=mode,c2=score is not None,
            log_branch=score[0] if score else None,allowed_total=score[1] if score else None,
            tokens=score[2] if score else None,delta_log_branch=score[0]-old[0] if score else None))
    table(N12/"N14_Construction_Ordering_Pilot.csv",records)
    report={}
    for m in {r["mode"] for r in records}:
        z=[r for r in records if r["mode"]==m]
        ok=[r for r in z if r["c2"]]
        report[m]=dict(valid=len(ok),n=len(z),mean_log_support=sum(x["log_branch"] for x in ok)/len(ok),
                                    mean_log_support_delta=sum(x["delta_log_branch"] for x in ok)/len(ok),
                                    token_sum=sum(x["tokens"] for x in ok))
    return dict(train=2400,validation=len(va),runtime_s=perf_counter()-t0,metrics=report,
                interpretation="Completed-graph teacher-forced ordering only. Learned prior uses terminal degrees and is not an online decoder.")

if __name__=="__main__":
    mode=sys.argv[1]
    result=(tiny if mode=="tiny" else ordering)()
    save(DATA/("constraints_"+mode+".json"),result)
    print(result,flush=True)
