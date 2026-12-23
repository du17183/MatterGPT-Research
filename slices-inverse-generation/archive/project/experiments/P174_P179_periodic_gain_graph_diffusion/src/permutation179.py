"""Preserve signed events across node/slot permutations; check cohort E2 bucketing."""
from collections import defaultdict,Counter
from itertools import product
from time import perf_counter
import random
from core179 import *
from gain179 import signed_records,formula,parse,forest_form,subgroup
from prob179 import branches,move,BETAS,ALL

def run():
    with gzip.open(checked(prior(124),"data/gauge_records.jsonl.gz"),"rt") as f:
        records=[json.loads(line) for line in f]
    rng=random.Random(176888)
    rows=[]
    for row in records:
        _,x,e,_=parse(row["raw"])
        es=signed_records(e)
        same_color=defaultdict(list)
        for i,z in enumerate(x):
            same_color[z].append(i)
        for mode in ("same_element_perm","arbitrary_node_reindex"):
            y=list(range(len(x)))
            if mode=="same_element_perm":
                for a in same_color.values():
                    repl=a.copy()
                    rng.shuffle(repl)
                    for old,new in zip(a,repl,strict=True):
                        y[old]=new
            else:
                rng.shuffle(y)
            inv={j:i for i,j in enumerate(y)}
            symbols=tuple(x[inv[j]] for j in range(len(y)))
            ee=tuple((y[u],y[v],t) for u,v,t in es)
            nr=signed_records(ee)
            assert tuple(symbols[y[i]] for i in range(len(y)))==x
            assert signed_records((inv[u],inv[v],t) for u,v,t in nr)==es
            b,c,w=forest_form(len(x),es)
            h,cc,ww=forest_form(len(x),nr)
            assert subgroup(tuple(sorted({v for z in w.values() for v in z})))==subgroup(tuple(sorted({v for z in ww.values() for v in z})))
            rows.append(dict(id=row["id"],mode=mode,moved=sum(u!=v for u,v in enumerate(y)),same_signed_events=True,
                             full_winding_subgroup_match=True))
    table(PHASE[176]/"P176_Node_Permutation_Results.csv",rows)
    q=defaultdict(set)
    with gzip.open(DATA/"Certified_Gain_Graphs.jsonl.gz","rt") as f:
        for record in map(json.loads,f):
            q[formula(record["atoms"])].add(record["composition"])
    assert not any(len(a)>1 for a in q.values())
    checks=0
    order=(2,0,3,1)
    perm=lambda s:tuple(s[i] for i in order)
    for z in product(ALL,repeat=4):
        for beta in BETAS:
            lookup={perm(x):p for x,p in branches(z,beta)}
            other=dict(branches(perm(z),beta))
            assert abs(sum(abs(a-other[k]) for k,a in lookup.items()))<1e-12 and set(lookup)==set(other)
            checks+=1
    save(DATA/"permutations.json",dict(node_cases=len(rows),slot_kernel_certifications=checks,formula_buckets=len(q),
         alternative_raw_comp_keys_for_same_formula=sum(len(v)>1 for v in q.values())))
if __name__=="__main__":
    cpu()
    run()
