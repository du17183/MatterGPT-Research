"""Locked two-round budget allocation on independently evaluated pilot pools."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path


def choose(metrics, mode, budget):
    n=len(metrics)
    if mode=="uniform":
        assert budget==2*n
        return [2]*n
    plan=[1]*n
    pressure=sum(m["singleton"] for m in metrics)/(4*n)
    for _ in range(budget-n):
        def value(i):
            if plan[i]>=4:
                return -1.
            f=metrics[i]["singleton"]
            if mode=="gt":
                return (f+.30)/(4+.30) + .035/(plan[i]+1)
            # Estimate diminishing discovery mass with shrinkage for small pilots.
            d=metrics[i]["doubleton"]
            left=(f+1.5*pressure)/5.5
            drop=(2*d+.35)/(5*(f+1.25))
            return left*(1-min(.62,drop))**(plan[i]-.5)
        target=max(range(n),key=lambda i:(value(i),-plan[i],-i))
        plan[target]+=1
    assert sum(plan)==budget and min(plan)>=1 and max(plan)<=4
    return plan


def main():
    p=ArgumentParser()
    for name in ("roster","pilot","out"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    roster=json.loads(a.roster.read_bytes())
    observed={}
    for d in sorted(a.pilot.glob("pool_*")):
        queue=json.loads((d/"queue.json").read_bytes())
        ids={r["target_id"] for r in queue}
        assert len(ids)==1 and len(queue)==4
        target=ids.pop()
        f=d/"pools.json"
        record,=json.loads(f.read_bytes()) if f.is_file() else [{"rows":[]}]
        freq=Counter(r["e3"] for r in record["rows"] if r["valid"])
        observed[target]=dict(singleton=list(freq.values()).count(1),doubleton=list(freq.values()).count(2),
                              valid=sum(freq.values()),unique=len(freq))
    assert set(observed)=={r["structure_group"] for r in roster}
    receipt={}
    for arm in ("uniform","gt","spectrum"):
        picks=[]
        for group in sorted({x["block"] for x in roster}):
            part=[x for x in roster if x["block"]==group]
            stats=[observed[x["structure_group"]] for x in part]
            quota=choose(stats,arm,2*len(part))
            picks.extend(dict(x,batch_quota=n) for x,n in zip(part,quota,strict=True))
        assert [x["structure_group"] for x in picks]==[x["structure_group"] for x in roster]
        (a.out/f"253-roster-{arm}.json").write_text(json.dumps(picks,ensure_ascii=False,indent=2)+"\n")
        receipt[arm]={r["structure_group"]:r["batch_quota"] for r in picks}
    (a.out/"253-quotas.json").write_text(json.dumps(dict(pilot=observed,plans=receipt),indent=2)+"\n")


if __name__=="__main__":
    main()
