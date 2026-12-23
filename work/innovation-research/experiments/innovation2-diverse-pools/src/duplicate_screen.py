"""Screen cheap pre-reconstruction duplicate signatures against archived E3 labels."""
from collections import Counter
from itertools import combinations,permutations,product
import json
from pathlib import Path

from pool_selection import structure, subtract

EXP=Path(__file__).resolve().parents[1]
HIST=EXP.parent/"innovation2-236-fixed/raw"
AXES=tuple(product(permutations(range(3)),product((-1,1),repeat=3)))


def normalize(edges):
    links={}
    for a,b,v in edges:
        links.setdefault(a,[]).append((b,v))
        links.setdefault(b,[]).append((a,tuple(-x for x in v)))
    p={}
    for a in sorted(links):
        if a in p:
            continue
        p[a]=(0,0,0)
        stack=[a]
        while stack:
            x=stack.pop()
            for y,v in sorted(links[x]):
                if y not in p:
                    p[y]=tuple(u+w for u,w in zip(p[x],v,strict=True))
                    stack.append(y)
    vals=[]
    for a,b,v in edges:
        s=subtract(v,subtract(p[b],p[a]))
        vals.append((a,b,min(s,tuple(-x for x in s)) if a==b else s))
    return tuple(sorted(vals))


def all_signatures(text):
    key,n,rank=structure(text.split())
    if n==0:
        return dict(literal=text,strict=key,gauge=key,axis_gauge=key,incidence=key),False
    head,edges=key
    gauge=normalize(edges)
    variants=(normalize([(a,b,tuple(v[i]*s for i,s in zip(order,sign,strict=True)))
                         for a,b,v in edges]) for order,sign in AXES)
    return dict(literal=text,strict=key,gauge=(head,gauge),axis_gauge=(head,min(variants)),
                incidence=(head,tuple(sorted((a,b) for a,b,_ in edges)))),(n==1 and rank==3)


def main():
    totals=Counter()
    confusion={}
    source=Counter()
    for q in sorted(HIST.glob("independent-*-fixed/pool_*/queue.json")):
        if not (q.parent/"pools.json").is_file():
            continue
        tokens=json.loads(q.read_bytes())
        pool=json.loads((q.parent/"pools.json").read_bytes())[0]
        truth={row["id"]:row for row in pool["rows"]}
        samples=[]
        for i,r in enumerate(tokens):
            signature,topology=all_signatures(r["slices"])
            outcome=json.loads((q.parent/f"draw-{i:03d}.runtime.json").read_bytes())["outcome"]
            eligible=topology and r["native_parse"]
            source[(eligible,outcome)]+=1
            if truth[r["request_id"]]["valid"]:
                samples.append((truth[r["request_id"]]["e3"],signature))
        for left,right in combinations(samples,2):
            match=left[0]==right[0]
            totals[str(match)]+=1
            for name,x in left[1].items():
                predict=x==right[1][name]
                confusion.setdefault(name,Counter())[f"{int(match)}{int(predict)}"]+=1
    summary=dict(pairs=dict(totals),signatures={k:dict(v) for k,v in confusion.items()},
             topology_outcomes=[dict(topology_eligible=ok,p96_outcome=outcome,n=n)
                                for (ok,outcome),n in source.items()],dataset="fixed236 historical, no new tuning data")
    (EXP/"raw/archived-duplicate-screen.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,indent=2))


if __name__=="__main__":
    main()
