"""Exact enumeration of whole-event reverse kernels and structural probability pushforward."""
from collections import defaultdict
from fractions import Fraction as F
from itertools import product, permutations
from codec184 import ROOT, dump, write_csv
from gfs184 import bellman, DBM

P=ROOT/"P182_reverse_diffusion_correctness"
MASK="MASK"
FAIL="FAIL"

# Keep slot IDs distinct in path probability. Aggregate labelled sets only on readout.
CASES = {
    1:((0,0),(0,0),(0,0)),
    2:((0,1),(0,1),(1,1)),
    3:((0,1),(1,2),(0,2),(2,2)),
}


def event(pair, x):
    return None if x is None else (*pair,(x,0,0))


def graph(pairs, state):
    return tuple(event(p,x) for p,x in zip(pairs,state,strict=True) if x not in (None,MASK))


def gauge_key(n, entries):
    from codec184 import expanded
    return tuple(sorted(expanded(n,tuple(sorted(entries)))[0]))


def valid(n,rows):
    return len(rows)==len(set(rows)) and bellman(n,rows)[0] is not None


def push(n, pairs, law):
    result=defaultdict(F)
    for state,w in law.items():
        key=FAIL if state==FAIL else gauge_key(n,graph(pairs,state))
        result[key]+=w
    assert sum(result.values())==1
    return result


def total_variation(a,b):
    return sum(abs(a.get(k,0)-b.get(k,0)) for k in set(a)|set(b))/2


def run():
    rows, transitions=[],[]
    for n,pairs in CASES.items():
        k=len(pairs)
        domain=(None,-2,-1,0,1,2)
        base = (F(2,12),F(1,12),F(2,12),F(3,12),F(3,12),F(1,12))
        clean=dict(zip(domain,base,strict=True))
        native_domain=(None,-1,0,1)
        native_dist={c:clean[c]/sum(clean[x] for x in native_domain) for c in native_domain}
        ext, native={},{ }
        forward=tuple(product((False,True),repeat=k))
        for t in (F(0), F(1,4),F(1,2),F(1)):
            assert sum(t**sum(mask)*(1-t)**(k-sum(mask)) for mask in forward)==1
        plans={}
        for domain_actual,dist,law in ((domain,clean,ext),(native_domain,native_dist,native)):
            for state in product(domain_actual,repeat=k):
                p=F(1)
                for x in state:
                    p*=dist[x]
                law[state]=p
            assert sum(law.values())==1
        terminal, exact, fixed = defaultdict(F),defaultdict(F),defaultdict(F)
        for state,mass in ext.items():
            if valid(n,graph(pairs,state)):
                exact[state]=mass
                terminal[state]=mass
            else:
                terminal[FAIL]+=mass
        z=sum(exact.values())
        for state in exact:
            exact[state]/=z
        for state,mass in native.items():
            key = state if valid(n,graph(pairs,state)) else FAIL
            fixed[key]+=mass
        assert all(state in terminal and state in exact for state in exact)
        for method in ("BF","DBM"):
            out=defaultdict(F)
            # Integrate uniformly over all reveal permutations. Conditional on one timeline,
            # each unmask event receives capped iid proposals from its slot's prior.
            for order in permutations(range(k)):
                layer={(MASK,)*k:F(1)}
                fails=F(0)
                for i in order:
                    new=defaultdict(F)
                    slot_proposal_count=0
                    for state,mass in layer.items():
                        current=graph(pairs,state)
                        closure=DBM(n) if method=="DBM" else None
                        if closure is not None:
                            for edge in current:
                                assert closure.add(edge)
                        allowed={}
                        for x,w in clean.items():
                            e=event(pairs[i],x)
                            rows_next=current if e is None else (*current,e)
                            ok = valid(n,rows_next) if closure is None else (
                                e is None or (e not in current and closure.feasible(e)))
                            if ok:
                                allowed[x]=w
                        z_local=sum(allowed.values())
                        r=(1-z_local)**8
                        fails+=mass*r
                        assert z_local>0  # NULL provides an extendable no-edge completion in this toy.
                        denom=sum(w*(1-r)/z_local for w in allowed.values())+r
                        assert denom==1
                        slot_proposal_count+=len(allowed)
                        for x,w in allowed.items():
                            s=state[:i]+(x,)+state[i+1:]
                            new[s]+=mass*w*(1-r)/z_local
                    if order==tuple(range(k)):
                        transitions.append(dict(n=n,method=method,slot=i,active_states=len(layer),reachable_next=len(new),
                             legal_symbols=slot_proposal_count,normalization_error="0",cumulative_fail=float(fails)))
                    layer=new
                layer[FAIL]=fails
                assert sum(layer.values())==1
                for state,value in layer.items():
                    from math import factorial
                    out[state]+=value/factorial(k)
            plans[method]=out
        assert plans["BF"]==plans["DBM"]
        assert all(plans["DBM"][state]>0 for state in exact)
        assert all(state==FAIL or state in exact for state in plans["DBM"])
        laws = dict(native=fixed,expanded_terminal=terminal,exact_joint=exact,reverse_bf=plans["BF"],reverse_dbm=plans["DBM"])
        for name,law in laws.items():
            gp=push(n,pairs,law)
            ref=push(n,pairs,exact)
            rows.append(dict(n=n,arm=name,complete_trials=len(native) if name=="native" else len(ext),
              complete_valid=sum(state!=FAIL for state in law),graph_classes=len(gp)-int(FAIL in gp),
              unresolved=0,fail_probability=float(law[FAIL]),tv_from_joint_graph_law=float(total_variation(gp,ref)),
              law_entropy_claim="none"))
    write_csv(P/"P182_Support_Completeness_Results.csv",rows)
    write_csv(P/"P182_Exact_Transition_Probability.csv",transitions)
    dump(ROOT/"data/probability_audit.json",dict(rows=rows,exact_checks=len(transitions),rules="Whole-event reveal. 8 iid proposals per slot. No inverse orbit size weight."))
if __name__=="__main__":
    run()
