"""Exact CPU oracles for periodic event corruption, reverse Bayes, and projection."""
from collections import defaultdict,Counter
from functools import lru_cache
from itertools import product
from statistics import median
from time import perf_counter
import numpy as np
from core179 import *
from gain179 import switch,forest_form,RAW_LABELS,chart
from periodic166 import Graph,equivalent

P=PHASE[176]
MASK=4
NULL=3
clean_categories=(0,1,2,NULL)
ALL=(*clean_categories,MASK)
BETAS=(.25,.5,1.)

def move(state,edges,phi):
    return tuple(x if x>=NULL else (x+phi[u]-phi[v])%3 for (u,v),x in zip(edges,state,strict=True))

def branches(x,beta):
    values=[((p,1-beta),(MASK,beta)) if p!=MASK else ((MASK,1.),) for p in x]
    for c in product(*values):
        y=tuple(v for v,p in c)
        q=float(np.prod([p for v,p in c]))
        if q:
            yield y,q

def by_mask_int(x,beta):
    """Independent closed-form enumeration by deleted index set."""
    available=[i for i,u in enumerate(x) if u!=MASK]
    for bits in range(1<<len(available)):
        take={j for i,j in enumerate(available) if bits&(1<<i)}
        p=(beta**len(take))*(1-beta)**(len(available)-len(take))
        if p:
            yield tuple(MASK if i in take else u for i,u in enumerate(x)),p

def tv(p,q):
    return sum(abs(p.get(x,0.)-q.get(x,0.)) for x in p.keys()|q.keys())/2.

def toy_graph(edges,x):
    # Actual coverage only. Explicit option tests a modular winding class on closed paths.
    present=[v for v,((i,j),q) in enumerate(zip(edges,x,strict=True)) if q<NULL]
    cov={u for i in present for u in edges[i]}
    selected=[(edges[i][0],edges[i][1],(x[i],0,0)) for i in present]
    _,_,c=forest_form(3,selected)
    winding=any(int(v[0])%3 for k in c.values() for v in k)
    return cov=={0,1,2},winding

def exact(edges,seed,kind):
    t0=perf_counter()
    switches=[(0,i,j) for i,j in product(range(3),repeat=2)]
    @lru_cache(None)
    def key(x):
        return min(move(x,edges,phi) for phi in switches)
    base=list(product(ALL,repeat=len(edges)))
    clean=list(product(clean_categories,repeat=len(edges)))
    prior_rng=np.random.default_rng(seed)
    weights=prior_rng.lognormal(sigma=1.1,size=len(clean))
    weights/=weights.sum()
    p0=dict(zip(clean,weights,strict=True))
    max_err=0.
    branches_tested=0
    observed=[]
    qs=[]
    q0=defaultdict(float)
    for row,p in p0.items():
        q0[key(row)]+=p
    obsN=len(q0)
    dist=[q0]
    reverses=[]
    for i,beta in enumerate(BETAS,1):
        Q={}
        for x in base:
            a=defaultdict(float)
            for y,p in branches(x,beta):
                a[key(y)]+=p
            independent=defaultdict(float)
            for y,p in by_mask_int(x,beta):
                independent[key(y)]+=p
            assert tv(a,independent)<1e-12 and abs(sum(a.values())-1.)<1e-12
            k=key(x)
            if k in Q:
                max_err=max(max_err,tv(a,Q[k]))
            else:
                Q[k]=a
            branches_tested+=1
        assert max_err<=1e-12
        joint=defaultdict(lambda:defaultdict(float))
        nxt=defaultdict(float)
        for x,w in dist[-1].items():
            for y,q in Q[x].items():
                val=w*q
                joint[y][x]+=val
                nxt[y]+=val
        pback={y:{x:w/nxt[y] for x,w in joint[y].items()} for y in joint}
        assert max(abs(sum(x.values())-1) for x in pback.values())<1e-12
        observed.append(dict(t=i,category_states=len(base),gauge_orbits=len(Q),realized=len(nxt),norm=sum(nxt.values())))
        reverses.append(pback)
        dist.append(nxt)
        qs.append(Q)
    all_noisy=(MASK,)*len(edges)
    assert len(dist[-1])==1 and abs(dist[-1][all_noisy]-1.)<1e-12
    # Base actual constrained final law and correct h-transform.
    accepted={k for k in q0 if all(toy_graph(edges,k))}
    constraint_mass=sum(q0[x] for x in accepted)
    assert 0<constraint_mass<1
    conditioned={x:q0[x]/constraint_mass for x in accepted}
    hs=[{x:float(x in accepted) for x in dist[0]}]
    for Pback in reverses:
        hs.append({y:sum(p*hs[-1][x] for x,p in d.items()) for y,d in Pback.items()})
    assert abs(hs[-1][all_noisy]-constraint_mass)<1e-12

    end={}
    for policy in ("bayes","each_transition_feasible","global_conditional","each_transition_MAP"):
        v={all_noisy:1.}
        for t in reversed(range(len(BETAS))):
            rev=reverses[t]
            acc=defaultdict(float)
            for y,w in v.items():
                values=rev[y]
                if policy=="each_transition_MAP":
                    argmax=max(values,key=lambda z:(values[z],z))
                    values={argmax:1.}
                elif policy=="each_transition_feasible":
                    values={x:p for x,p in values.items() if hs[t][x]>0.}
                elif policy=="global_conditional":
                    values={x:p*hs[t][x] for x,p in values.items() if hs[t][x]>0.}
                z=sum(values.values())
                assert z>0.
                for x,p in values.items():
                    acc[x]+=w*p/z
            v=acc
        end[policy]=v
    assert tv(end["bayes"],q0)<1e-12
    assert tv(end["global_conditional"],conditioned)<1e-12
    simple_final_MAP=max(conditioned,key=lambda s:(conditioned[s],s))
    final_tv=tv({simple_final_MAP:1.},conditioned)
    metrics=dict(kind=kind,seed=seed,elapsed_s=perf_counter()-t0,nonnull_training=False,raw_clean_states=len(clean),
      clean_gauge_orbits=obsN,state_count=len(base),checked_transition_laws=branches_tested,
      gauge_tv_max=max_err,valid_clean_unconditional=constraint_mass,
      final_conditioned_TV=tv(end["global_conditional"],conditioned),
      restricted_stepwise_TV=tv(end["each_transition_feasible"],conditioned),
      final_MAP_TV=final_tv,stepwise_MAP_validity=sum(w for x,w in end["each_transition_MAP"].items() if x in accepted))
    truth=[]
    for k,p in sorted(q0.items()):
        truth.append(dict(kind=kind,seed=seed,orbit=str(k),probability_before=p,constraint_valid=k in accepted,
          posterior_conditional=conditioned.get(k,0.),early_filter=end["each_transition_feasible"].get(k,0.),
          constrained_bayes=end["global_conditional"].get(k,0.),terminal_MAP_probability=float(k==simple_final_MAP)))
    # Exact additive score projection in common slot coordinates. Independent brute force.
    small_rng=np.random.default_rng(seed+93)
    pro=[]
    for it in range(12):
        pred=list(small_rng.normal(size=(len(edges),len(clean_categories))))
        # 12 controls, choose an actual plotted/visible insertion only in constant known coordinates.
        anchor=it%len(edges)
        known=int(small_rng.integers(0,4)) if it%3 else None
        scoped=[x for x in clean if known is None or x[anchor]==known]
        feas=[x for x in scoped if key(x) in accepted]
        if not feas:
            pro.append(dict(kind=kind,seed=seed,example=it,variables=len(edges),domain=len(scoped),
                            feasible_count=0,best_ok=False,solver="exhaustive",gap="INFEASIBLE"))
            continue
        st=perf_counter()
        ge=max(scoped,key=lambda x:sum(pred[i][x[i]] for i in range(len(edges))))
        answer=max(feas,key=lambda x:sum(pred[i][x[i]] for i in range(len(edges))))
        scores=np.array(pred)[np.arange(len(edges))[:,None],np.array(feas).T].sum(0)
        assert abs(max(scores)-sum(pred[i][answer[i]] for i in range(len(edges))))<1e-11
        pro.append(dict(kind=kind,seed=seed,example=it,variables=len(edges),domain=len(scoped),feasible_count=len(feas),
                        greedy_valid=key(ge) in accepted,best_ok=all(toy_graph(edges,answer)),solver="exhaustive",
                        gap=0,changed_slots=sum(a!=b for a,b in zip(ge,answer,strict=True)),
                        seconds=perf_counter()-st,timeout=False))
    return metrics,truth,pro,observed

def witnesses():
    # A pure lattice-image alphabet cannot be global under an integer gauge action.
    e=[(0,1,(1,0,0)),(0,1,(-1,0,0))]
    s=switch(e,[(1,0,0),(0,0,0)])
    assert s[0][2] not in RAW_LABELS
    clipped=[(u,v,tuple(max(-1,min(1,i)) for i in t)) for u,v,t in s]
    assert forest_form(2,s)[0]==forest_form(2,e)[0]!=forest_form(2,clipped)[0]
    # Masking then canonicalizing is not the same as masking a clean anchor chart.
    x=[(0,1,(0,0,0)),(0,1,(1,0,0))]
    y=[(0,1,(-1,0,0)),(0,1,(1,0,0))]
    assert x[1:]==y[1:]
    mask_after_x=forest_form(2,x)[0][1:]
    mask_after_y=forest_form(2,y)[0][1:]
    assert mask_after_x!=mask_after_y
    assert forest_form(2,x[1:])[0]==forest_form(2,y[1:])[0]
    # Linking components can be gauge trivial, while closing an alternate path has a gain.
    # The same visible state contains no preferred relative integer position of components.
    yes=equivalent(Graph.from_edges(("C","O"),[(0,1,(0,0,0))]),Graph.from_edges(("C","O"),[(0,1,(4,-1,2))]))
    assert yes.verdict=="EQUAL"
    return {
      "integer_support_counterexample":dict(before=e,switched=s,clipped=clipped),
      "hidden_anchor_counterexample":dict(x=x,y=y,unmasked_survivor=y[1:],wrong_x=mask_after_x,wrong_y=mask_after_y),
      "disconnected_reference":dict(relative_anchor_is_unidentified=True),
    }

if __name__=="__main__":
    cpu()
    receipt=witnesses()
    a=[]
    pp=[]
    bb=[]
    oo=[]
    for seed in (17611,17612,17613,17614):
        for edges,case in ((((0,1),(1,2),(2,0),(0,1)),"triangle_parallel"),
                           (((0,1),(1,2),(2,0),(0,0)),"triangle_self_image")):
            metrics,truth,project,obs=exact(edges,seed,case)
            a.append(metrics);pp.extend(project);bb.extend(truth)
            oo.extend(dict(kind=case,seed=seed,**v) for v in obs)
    table(P/"P176_Gauge_Equivariance_Results.csv",a)
    table(P/"P176_Exact_Enumeration_Results.csv",bb)
    table(P/"P176_Exact_Projection_Cases.csv",pp)
    table(P/"P176_Reverse_Diffusion_Normalization.csv",oo)
    save(DATA/"probability.json",dict(witnesses=receipt,metrics=a,projection_cases=len(pp),
         projection_feasible=sum(x["best_ok"] for x in pp),
         projection_infeasible=sum(not x["best_ok"] for x in pp),
         greedy_valid=sum(x.get("greedy_valid",False) for x in pp),
         median_projection_ms=median(x["seconds"] for x in pp if x["best_ok"])*1000))
