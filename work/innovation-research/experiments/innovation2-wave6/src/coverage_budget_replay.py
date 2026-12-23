"""Paired historical screening of request-budget allocation, with target floors."""
from argparse import ArgumentParser
from collections import Counter
from itertools import chain
import json
import math
from pathlib import Path
from random import Random
from statistics import mean


def load(p):
    roster=[]
    for d in sorted(p.glob("pool_*")):
        f=d/"pools.json"
        if not f.is_file():
            continue
        pool,=json.loads(f.read_bytes())
        items=[]
        for i,entry in enumerate(pool["rows"]):
            trial=json.loads((d/f"draw-{i:03d}.runtime.json").read_bytes())
            duration=max(.001,trial["end"]-trial["start"])
            items.append((entry["e3"] if entry["valid"] else None,duration,int(entry["joint"])))
        if len(items)>=8:
            roster.append(items)
    return roster


def allocate(rows, reference, floor, mode):
    arms=len(rows)
    N=arms*reference
    takes=[0]*arms
    histories=[Counter() for _ in rows]
    compute=[0.]*arms
    joint=[0]*arms
    def add(i):
        key,t,value=rows[i][takes[i]]
        takes[i]+=1
        compute[i]+=t
        joint[i]+=value
        if key is not None:
            histories[i][key]+=1
    for i in range(arms):
        for _ in range(floor):
            add(i)
    for j in range(floor*arms,N):
        if mode=="fixed":
            i=(j-floor*arms)%arms
        else:
            priorities=[]
            for k in range(arms):
                n=takes[k]
                singletons=sum(v==1 for v in histories[k].values())
                bonus=.15*math.sqrt(math.log(j+2)/n)
                q=singletons/n+bonus
                if mode=="wall-aware":
                    # Shrink both quantities using two pooled pseudo-observations.
                    pooled=(sum(compute)/sum(takes))
                    q=(singletons+.35)/(n+.7)+bonus
                    q/=max(.4*pooled,(compute[k]+2*pooled)/(n+2))
                elif mode=="joint-aware":
                    harmonic=(joint[k]+1)/(n+2)
                    q*=.5+harmonic
                priorities.append(q if n<len(rows[k]) else -1)
            i=max(range(arms),key=lambda k: (priorities[k],-takes[k]))
        add(i)
    return (sum(map(len,histories)),sum(compute),sum(joint),
            sum(len(c)>=3 for c in histories),max(takes))


def main():
    p=ArgumentParser()
    p.add_argument("out",type=Path)
    p.add_argument("sources",type=Path,nargs="+")
    args=p.parse_args()
    out={}
    for i,source in enumerate(args.sources):
        pools=load(source)
        if len(pools)<4: continue
        rng=Random(881253)
        methods=("fixed","good-ucb","wall-aware","joint-aware")
        rounds={t:[] for t in methods}
        for _ in range(600):
            draws=[rng.sample(rows,len(rows)) for rows in pools]
            for m in methods:
                rounds[m].append(allocate(draws,6,3,m))
        out[source.name]=dict(targets=len(pools), trials=600, units=["reasonable_unique","serial_P96_worker_s",
            "ALIGNN_joint","targets_with_three_unique","maximum_draws"], mean={m:[mean(v) for v in zip(*x)]
            for m,x in rounds.items()})
    args.out.write_text(json.dumps(out,indent=2)+"\n")


if __name__=="__main__":
    main()
