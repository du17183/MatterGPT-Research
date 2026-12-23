from collections import defaultdict
from random import Random
from time import perf_counter
import csv
from lab268 import *
from confirm import bci
from generation_pilots import reachable,terminal
from reliability_pilots import seed_pool, reference_mask, faultsets

def mini_oracle():
    cases=[
        ("good-last-axis","C C 0 1 ooo 0 1 +oo 0 1 o+o 0 1",2),
        ("many-duplicates","C C 0 1 ooo 0 1 ooo 0 1 ooo 0 1",2),
        ("single-self-image","C 0 0",2),
        ("self-mirror-multiple","C 0 0 ooo 0 0 +oo 0 0 o+o 0 0",2),
        ("pending-endpoint","C C 0 1 ooo 0 1 +oo 0 1 o+o 0",3),
        ("third-node","C C O 0 1 ooo 0 1 +oo 0 1 o+o 0",3),
        ("no-more-budget","C C 0 1 ooo 0 1 +oo 0 1 o+o 0 1",1),
    ]
    fallback=new_mask()
    out=[]
    for k,w,h in cases:
        s=state_at([C2.stoi[t] for t in w.split()])
        if s.phase=="image":
            ext=[(t,) for t in fallback.edge_ids]
        elif s.phase=="second":
            ext=[(j,k) for j in fallback.index_ids[:s.n] for k in fallback.edge_ids]
        else:raise ValueError(s.phase)
        count=0
        for z in ext:
            p=cloned(s)
            for u in z:p.append(TOKENS[u])
            count+=len(z)+1<=h and terminal(p)
        a,n=reachable(s,h,"bfs",2000)
        b,m=reachable(s,h,"bounded",2000)
        assert a==b==("YES" if count else "NO"),(k,count,a,b)
        out.append(dict(case=k,text=w,h=h,complete_candidates=len(ext),count_legal=count,
                        bfs_state=a,bfs_nodes=n,bounded_nodes=m,source="independent hand-enumerated toy oracle"))
    table(STAGES[269]/"toy_oracle.csv",out)

def compare():
    r,_=dataset("held")
    g=seed_pool(r)
    classes=defaultdict(list)
    for z in g:classes[z["sig"]].append(z)
    old=list(csv.DictReader((STAGES[289]/"I18_independent_mutants.csv").open()))
    wells={(int(k["seed"]),k["method"]):k for k in old}
    total=[]
    for s in range(8):
        rng=Random(SEED+s)
        order=sorted(classes)
        rng.shuffle(order)
        for mode in ("fixed_crossed","generic_feature_coverage"):
            if mode=="fixed_crossed":
                q=[rng.choice(classes[order[i%len(order)]]) for i in range(192)]
            else:
                seen=[set() for _ in range(4)]; available=list(order); reorder=[]
                while available:
                    j=max(available,key=lambda t:sum(x not in seen[k] for k,x in enumerate(t)))
                    available.remove(j)
                    for k,x in enumerate(j):seen[k].add(x)
                    reorder.append(j)
                q=[rng.choice(classes[reorder[i%len(reorder)]]) for i in range(192)]
            found={}
            start=perf_counter()
            for j,z in enumerate(q,1):
                m=reference_mask(z["parsed"],z["b"])
                for k in faultsets(z["parsed"],z["b"],m): found.setdefault(k,j)
            total.append(dict(seed=s,arm=mode,found16=sum(v<=16 for v in found.values()),
               found48=sum(v<=48 for v in found.values()),found192=len(found),seconds=perf_counter()-start,
               target_blocks=len(set(z["target"] for z in q))))
    table(STAGES[289]/"I18_strong_template_sensitivity.csv",total)
    out0=[]
    for q in ("fixed_crossed","generic_feature_coverage"):
        z=[int(wells[v["seed"],"topology"]["found16"])-v["found16"] for v in total if v["arm"]==q]
        u,l,h=bci(z)
        out0.append(dict(stage="I18",scope="P289 same holdout, post-confirmation sensitivity",
                     cmp=f"topology-{q}",metric="injected_types_first16",
                     diff=u,lo=l,hi=h,n_units=len(z),gate=u>=.5 and l>0))
    table(STAGES[289]/"I18_strong_template_effects.csv",out0)

if __name__=="__main__":
    mini_oracle()
    compare()
