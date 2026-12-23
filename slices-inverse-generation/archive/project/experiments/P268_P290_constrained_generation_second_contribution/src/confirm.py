"""Registered holdout fuzzing and budget-matched archived action replay."""
from collections import Counter,defaultdict
from itertools import zip_longest
from math import sqrt,log,exp
from random import Random
from statistics import mean
from time import perf_counter
import numpy as np
from lab268 import *
from reliability_pilots import fuzz

BUDGET=6000

def bci(d):
    x=np.asarray(d,dtype=float)
    if len(x)<2:raise ValueError("empty paired targets")
    rng=np.random.default_rng(SEED)
    boots=x[rng.integers(0,len(x),size=(20000,len(x)))].mean(-1)
    return float(x.mean()),*map(float,np.quantile(boots,[.025,.975]))

def budgets(dev,test,phase):
    prior=(sum(r["joint"] for r in dev)+1)/(len(dev)+2)
    keys=sorted(set(r["target"] for r in test))
    candidate_by=defaultdict(list)
    for r in test:candidate_by[r["target"]].append(r)
    k=Counter()
    for code in range(12):
        rng=Random(SEED+code)
        order=keys.copy();rng.shuffle(order)
        ti={}
        for key in keys:
            rr=sorted(candidate_by[key],key=lambda r:r["draw"]);rng.shuffle(rr);ti[key]=rr
        for arm in ("quota","ucb","cost_feedback"):
            seen=defaultdict(set)
            completed=Counter()
            used=Counter()
            reward=Counter()
            total_cost=0
            for i in range(96):
                available=[j for j in order if completed[j]<len(ti[j])]
                if not available or total_cost>=BUDGET:break
                if i<len(keys) or arm=="quota":
                    q=min(available,key=lambda c:(completed[c],order.index(c)))
                else:
                    def merit(j):
                        n=completed[j]
                        post=(reward[j]+2*prior)/(n+2)
                        if arm=="ucb":
                            return post+.17*sqrt(log(i+1)/(n+1))
                        return (post+.05/sqrt(n+1))/((used[j]+2*128)/(n+2))
                    q=max(available,key=merit)
                r=ti[q][completed[q]]
                physical=len(r["tokens"])+int(r["status"]=="EOS")
                tokens=min(BUDGET-total_cost,physical)
                total_cost+=tokens;used[q]+=tokens
                if tokens!=physical:
                    k[(code,arm,q,"censored")]+=1
                    break
                completed[q]+=1
                qualified_unique=r["qualified"] and r["e3"] not in seen[q]
                score=bool(qualified_unique and r["joint"])
                if qualified_unique:seen[q].add(r["e3"])
                reward[q]+=score
                k[(code,arm,q,"reasonable_unique")]+=qualified_unique
                k[(code,arm,q,"reconstruction_s")]+=float(r["wall_s"] or 0)
            for j in keys:
                k[(code,arm,j,"reward")]=reward[j]
                k[(code,arm,j,"tokens")]=used[j]
                k[(code,arm,j,"completed")]=completed[j]
    records=[dict(phase=phase,seed=s,arm=a,target=t,**{m:k[s,a,t,m] for m in (
       "reward","tokens","completed","censored","reasonable_unique","reconstruction_s")})
       for s in range(12) for a in ("quota","ucb","cost_feedback") for t in keys]
    contrasts=[]
    for bas in ("quota","ucb"):
        dd=[mean((k[s,"cost_feedback",t,"reward"]-k[s,bas,t,"reward"])/8 for s in range(12)) for t in keys]
        u,l,h=bci(dd)
        contrasts.append(dict(stage="I16",scope=phase,cmp=f"cost_feedback-{bas}",metric="joint_unique_per_frozen_request_pool",
             diff=u,lo=l,hi=h,n_units=len(dd),gate=(u>=.03 and l>0)))
    return records,contrasts

def main():
    start=perf_counter()
    frozen()
    dev,_=dataset("dev")
    disc,_=dataset("disc")
    p289=STAGES[289]
    bill,delta=budgets(dev,disc,"discovery")
    table(STAGES[284]/"equal_token_replay.csv",bill)
    table(STAGES[284]/"equal_token_effects.csv",delta)
    # I18 held-out target replay required by prewritten follow-up. No other programme touches heldout.
    selected,hashes=dataset("held")
    save(p289/"heldout_asset_lock.json",hashes)
    assert not {r["target"] for r in dev+disc}&{r["target"] for r in selected}
    assert not {r["condition"] for r in dev+disc}&{r["condition"] for r in selected}
    f=fuzz(selected,p289,"independent_archive")
    z=list(csv.DictReader((p289/"I18_independent_mutants.csv").open()))
    by={(int(r["seed"]),r["method"]):r for r in z}
    same=True
    for a in ("random","template"):
        ds=[int(by[s,"topology"]["found16"])-int(by[s,a]["found16"]) for s in range(8)]
        u,l,h=bci(ds)
        q=[int(by[s,"topology"]["found192"])-int(by[s,a]["found192"]) for s in range(8)]
        delta.append(dict(stage="I18",scope="heldout real B1 requests, same fault injections",cmp=f"topology-{a}",
            metric="injected_types_first16",diff=u,lo=l,hi=h,n_units=len(ds),gate=(u>=.5 and l>0 and min(q)>=0)))
    if all(r["gate"] for r in delta if r["stage"]=="I16"):
        l0,d0=budgets(dev,selected,"heldout")
        table(p289/"I16_independent_token_replay.csv",l0)
        delta+=d0
    table(p289/"paired_mechanisms.csv",delta)
    save(p289/"confirmation_receipt.json",dict(seconds=perf_counter()-start,requests=len(selected),I18=f,
         all_real_production_bugs_found=0,independent_training_seeds=0,p146_final_read=False,
         I16_independent_attempted=(p289/"I16_independent_token_replay.csv").exists()))
    print("P289 confirmation complete",flush=True)
if __name__=="__main__":
    main()
