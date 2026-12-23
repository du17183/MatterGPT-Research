"""Bounded equivalence registry and independently checkable negative controls."""
from collections import Counter,defaultdict
from time import perf_counter
from itertools import product
from core179 import *
from periodic166 import Graph,equivalent
from gain179 import RAW_LABELS,chart,forest_form,signed_records,switch,as_words,c2,read_corpus
from prob179 import toy_graph,NULL

def equivalences():
    group=defaultdict(list)
    with gzip.open(DATA/"Certified_Gain_Graphs.jsonl.gz","rt") as f:
        for record in map(json.loads,f):
            group[record["composition"]].append(record)
    outputs=[]
    audit=[]
    seen_comp_can_hold=0
    for key,members in sorted(group.items()):
        if len(members)==1:
            e=members[0]
            outputs.append(dict(id=e["id"],split=e["split"],composition=key,representative=e["id"],
                evidence="composition singleton",known=True))
            continue
        reps=defaultdict(list)
        cases=[]
        for row in sorted(members,key=lambda r:r["id"]):
            g=Graph.from_edges(row["atoms"],row["native_edges"])
            representative=row["id"]
            known=True
            for other,h in reps[g.bucket]:
                q=equivalent(g,h)
                audit.append(dict(id=row["id"],other=other,verdict=q.verdict,composition=key))
                if q.verdict=="EQUAL":
                    representative=other
                    known=True
                    break
                if q.verdict=="UNKNOWN":
                    known=False
            if representative==row["id"]:
                reps[g.bucket].append((representative,g))
            cases.append(dict(id=row["id"],split=row["split"],composition=key,
                              representative=representative,
                              evidence="exact or distinct invariant" if known else "comparison cap",
                              known=known))
        if any(not r["known"] for r in cases):
            # Unresolved representatives can alias other representatives in a bucket.
            for z in cases:
                z["eligible_for_nested_split"]=False
        elif len({z["representative"] for z in cases})>1 and all(z["split"]=="Train" for z in cases):
            seen_comp_can_hold+=1
            for z in cases:
                z["eligible_for_nested_split"]=True
        outputs.extend(cases)
    table(PHASE[175]/"P175_E2_Registry.csv",outputs)
    table(PHASE[175]/"P175_E2_Comparison_Receipts.csv",audit)
    assert len(outputs)==24324
    save(DATA/"e2.json",dict(groups=len({z["representative"] for z in outputs}),
             unresolved=sum(not z["known"] for z in outputs),pair_tests=len(audit),
             counts=Counter(a["verdict"] for a in audit),
             train_same_composition_disjoint_E2_groups_potential=seen_comp_can_hold))
def controls():
    # Acyclic topology: removing tree representations retains a zero periodic span.
    graph=(("Si","Si"),[(0,1,(1,0,0))])
    base=forest_form(len(graph[0]),graph[1])
    assert base[2]=={}
    # Same graph rank and SNF can carry different adjacency and fixed-node labels.
    g=Graph.from_edges(("Si","Si"),[(0,0,(1,0,0)),(0,1,(0,0,0))])
    p=Graph.from_edges(("Si","Si"),[(0,1,(0,0,0)),(0,1,(1,0,0))])
    assert equivalent(g,p).verdict=="DIFFERENT"
    pairs=[(u,v,(a,0,0)) for u,v in ((0,1),(1,2),(2,0)) for a in range(-3,4)]
    ntest=0
    for e0,e1,e2 in product(pairs[:7],pairs[7:14],pairs[14:]):
        ee=(e0,e1,e2)
        ans,work=chart(3,ee)
        expected=any(all(abs(e[2][0]+k[e[0]]-k[e[1]])<=1 for e in ee)
                     for p,q in product(range(-9,10),repeat=2) for k in ((0,p,q),))
        assert bool(ans is not None)==expected
        ntest+=1
    edges=((0,1),(1,2),(2,0),(0,1))
    infeasible=[x for x in product(range(4),repeat=4) if x[1]==x[2]==NULL and toy_graph(edges,x)[0]]
    assert not infeasible
    # Signed raw self-loop mirror records are kept, even though the physical graph compares equal.
    e=((0,0,(1,0,0)),(0,0,(-1,0,0)),(0,0,(1,0,0)))
    assert len(signed_records(e))==2
    assert len(Graph.from_edges(["Si"],e).edges)==1
    save(DATA/"domain_controls.json",dict(independent_cube_bruteforce=ntest,
       native_loop_record_count=2,physical_e2_loop_count=1,
       synthetic_no_allowable_projection=True,same_SNF_nonisomorphic_pair=True))
if __name__=="__main__":
    cpu()
    {"equivalences":equivalences,"controls":controls}[sys.argv[1]]()
