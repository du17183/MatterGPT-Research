"""Bounded readout diagnostic for native chart sensitivity."""
from collections import defaultdict
from time import perf_counter
import random
from core179 import *
from gain179 import *

def alternate(n,edges,base,rng):
    adj=[[] for i in range(n)]
    for u,v,t in edges:
        if u==v:
            continue
        adj[u].append((v,t))
        adj[v].append((u,neg(t)))
    phi=[list(t) for t in base]
    roots=set(forest_form(n,edges)[1])
    for _ in range(4):
        order=list(range(n))
        rng.shuffle(order)
        for u in order:
            if u in roots or not adj[u]:
                continue
            for k in range(3):
                # -1 <= t_uv + phi_u - phi_v <= 1
                lo=max(-1+phi[v][k]-t[k] for v,t in adj[u])
                hi=min(1+phi[v][k]-t[k] for v,t in adj[u])
                assert lo<=phi[u][k]<=hi
                phi[u][k]=rng.randint(lo,hi)
    return tuple(tuple(x) for x in phi)

def run():
    previous=csv_rows(PHASE[176]/"P176_Bounded_Chart_Projection.csv")
    bad={x["id"] for x in previous if x["original_native"]=="True" and x["projected_native"]=="False"}
    if not bad:
        table(PHASE[176]/"P176_Chart_Native_Recovery_Diagnostic.csv",[dict(status="NOT_RUN",reason="no divergence")])
        return
    # Exact closed projection failures in this archive all reside in Validation.
    by={z["id"]:z for z in read_corpus()[1] if z["id"] in bad}
    assert set(by)==bad
    detail=[]
    recovered=[]
    for q in sorted(bad):
        r=by[q]
        h,s,e,_=parse([TOKENS[i] for i in r["tokens"]])
        base=forest_form(len(s),signed_records(e))[0]
        p,_=chart(len(s),base)
        assert p is not None
        mask=as_words(h,s,switch(base,p))
        assert not C2.native(" ".join(mask))
        drawn={p}
        rng=random.Random(int(stable(("P176 post-outcome diagnostic",q))[:16],16))
        for k in range(1,17):
            now=perf_counter()
            p=alternate(len(s),base,p,rng)
            if p in drawn:
                detail.append(dict(id=q,attempt=k,status="DUPLICATE",native=False,seconds=perf_counter()-now))
                continue
            drawn.add(p)
            new=switch(base,p)
            assert forest_form(len(s),new)[0]==base
            tokens=as_words(h,s,new)
            assert c2(tokens)
            ok=C2.native(" ".join(tokens))
            detail.append(dict(id=q,attempt=k,status="ACCEPTED" if ok else "NATIVE_REJECTED",
                              native=ok,seconds=perf_counter()-now,representative=" ".join(tokens),offsets=repr(p)))
            if ok:
                recovered.append(q)
                break
    table(PHASE[176]/"P176_Chart_Native_Recovery_Diagnostic.csv",detail)
    save(DATA/"chart_recovery.json",dict(n=len(bad),recovered=len(recovered),ids=recovered,time_s=sum(z["seconds"] for z in detail)))

if __name__=="__main__":
    cpu()
    run()
