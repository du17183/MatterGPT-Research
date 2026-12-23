"""Exact projected C2 quotient and bounded terminal clause learning."""
from collections import Counter,defaultdict
from dataclasses import replace
from functools import lru_cache
from time import perf_counter
from statistics import median
from core173 import *
from formal173 import Abstract, CompiledMasks, Masks, C2, Prefix, TOKENS, WINDOW, state_mask, lower_bound

def projection(a):
    if a.phase=="image":
        return replace(a,c=a.c|(1<<a.u)|(1<<a.v),u=None,v=None)
    if a.phase=="second" and (a.c>>a.u)&1:
        return replace(a,u=-1)
    return a

def projected_transition(a,word):
    if a.phase=="image" and word!="<":
        return Abstract("edge",a.n,a.c)
    if a.phase=="second" and word!="<":
        return Abstract("image",a.n,a.c|((1<<a.u) if a.u!=-1 else 0)|(1<<int(word)))
    return projection(a.step(word))

class ProjectedMasks(CompiledMasks):
    def keys(self,s):
        k=super().keys(s)
        if k[0]=="image":
            _,n,b,u,v=k
            return ("image",n,b|(1<<u)|(1<<v),None,None)
        if k[0]=="second":
            p,n,b,u,v=k
            return (p,n,b,-1 if (b>>u)&1 else u,v)
        return k

    def cutoffs(self,key):
        if key[0]=="image":
            return ((1+lower_bound(key[1]-key[2].bit_count()),self.edge_ids),)
        if key[0]=="second" and key[3]==-1:
            _,n,c,_,_=key
            missing=n-c.bit_count()
            choices=self.index_ids[:n]
            a,b=2+lower_bound(missing),2+lower_bound(missing-1)
            if a==b:
                return ((a,choices),)
            covered=tuple(token for i,token in enumerate(choices) if (c>>i)&1)
            free=tuple(token for i,token in enumerate(choices) if not (c>>i)&1)
            return tuple((cut,m) for cut,m in ((b,free),(a,covered)) if m)
        return super().cutoffs(key)

def sample():
    _,val=training_rows()
    orig=Masks(C2)
    a=ProjectedMasks(C2)
    comp=CompiledMasks(C2)
    rows=val[192:384]
    identity=[]
    checks=Counter()
    sets=defaultdict(set)
    for row in rows:
        state=Prefix(C2)
        for j,i in enumerate(row["tokens"]):
            b=WINDOW-j
            base=orig.allowed_ids(state,b)
            assert base==a.allowed_ids(state,b)==comp.allowed_ids(state,b)
            x=Abstract.of(state)
            q=projection(x)
            assert base==state_mask(a,q,b)
            for tok in base:
                if state.phase=="ended":
                    continue
                true=projection(x.step(TOKENS[tok]))
                assert projected_transition(q,TOKENS[tok])==true
                checks["allowed_successors"]+=1
            checks["positions"]+=1
            sets["native"].add((x,b))
            sets["projected"].add((q,b))
            state.append(TOKENS[i])
        identity.append(dict(id=row["id"],n=len(row["tokens"])))
    declared2=[Abstract("second",4,15,0),Abstract("second",4,15,1)]
    declared3=[Abstract("image",4,3,2,0),Abstract("image",4,3,2,1)]
    for pair in (declared2,declared3):
        assert pair[0]!=pair[1] and projection(pair[0])==projection(pair[1])
        for b in range(1,19):
            assert state_mask(orig,pair[0],b)==state_mask(orig,pair[1],b)==state_mask(a,projection(pair[0]),b)
    finite={(Abstract(),11)}
    alphabet={C2.stoi[x] for x in ("C","O","0","1","2","ooo","+oo","<") if x in C2.stoi}
    for budget in reversed(range(12)):
        for x,b in list(finite):
            if budget!=b:
                continue
            new=projection(x)
            assert state_mask(orig,x,b)==state_mask(a,new,b)
            if b and x.phase!="ended":
                for i in set(state_mask(orig,x,b))&alphabet:
                    y=x.step(TOKENS[i])
                    assert projected_transition(new,TOKENS[i])==projection(y)
                    if y.n<=3:
                        finite.add((y,b-1))
    timings=[]
    arms=(Masks,CompiledMasks,ProjectedMasks)
    for rep in range(8):
        for cls in arms[rep%3:]+arms[:rep%3]:
            m=cls(C2)
            start=perf_counter()
            for row in rows:
                s=Prefix(C2)
                for j,i in enumerate(row["tokens"]):
                    m.allowed_ids(s,WINDOW-j)
                    s.append(TOKENS[i])
            timings.append(dict(repeat=rep,algorithm=cls.__name__,elapsed=perf_counter()-start,
                                hits=m.hits,misses=m.misses,intervals=m.saved_intervals))
    table(F/"F03_Heldout_Projection_Timings.csv",timings)
    table(F/"F03_Heldout_Projection_Identities.csv",identity)
    return dict(checks=checks,finite_states=len(finite),duplicate_signature_groups={k:len(v) for k,v in sets.items()},
                mean_cache_misses={k.__name__:median(x["misses"] for x in timings if x["algorithm"]==k.__name__) for k in arms},
                medians={k.__name__:median(x["elapsed"] for x in timings if x["algorithm"]==k.__name__) for k in arms})

def learn():
    raw=csv_rows(F/"F02_Terminal_Refinement_Replay.csv")
    train=[r for r in raw if r["cohort"]=="P115_C2_MLE" and r["test"]!="NO_TERMINAL"]
    hypotheses=sorted({c for r in train for c in r["reasons"].split("|") if c})
    accepted=[]
    available=[set(r["reasons"].split("|")) for r in train if r["native"]=="False"]
    positives=[set(r["reasons"].split("|")) for r in train if r["native"]=="True"]
    order=[]
    for step in range(len(hypotheses)):
        safe=[(sum(x in r for r in available),x) for x in hypotheses
              if x not in accepted and not any(x in r for r in positives)]
        if not safe:
            break
        utility,x=max(safe)
        if utility==0:
            break
        accepted.append(x)
        available=[r for r in available if x not in r]
        order.append(dict(refinement_step=step+1,added=x,covered=utility,residual=len(available)))
    table(F/"F02_Refinement_Order.csv",order)
    outs=[]
    for c in ("P115_C2_MLE","P116_C2"):
        a=[r for r in raw if r["cohort"]==c and r["test"]!="NO_TERMINAL"]
        for mode,clauses in (("none",[]),("learned_from_P115",accepted),("all_native_necessary",hypotheses)):
            b=[r for r in a if set(r["reasons"].split("|"))&set(clauses)]
            outs.append(dict(cohort=c,policy=mode,readable=len(a),gate_reject=len(b),safe=sum(z["native"]=="False" for z in b),
                             false_reject=sum(z["native"]=="True" for z in b),clauses="|".join(clauses)))
    table(F/"F02_Refinement_Transfer.csv",outs)
    return dict(order=order,results=outs)

if __name__=="__main__":
    assert_cpu()
    mode=sys.argv[1]
    res={"projection":sample,"learn":learn}[mode]()
    gt("formal_"+mode,res)
    print(res,flush=True)
