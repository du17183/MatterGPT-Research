"""Compute paired target-level downstream generation metrics from original receipts."""
from argparse import ArgumentParser
from collections import Counter
import hashlib
import json
from pathlib import Path
from random import Random


METRICS = ("requests", "native", "reasonable", "unique", "selected_unique", "alignn_joint", "selected_joint")


def load(path):
    rows = []
    for d in sorted(path.glob("pool_*")):
        queue = json.loads((d/"queue.json").read_bytes())
        evaluation = json.loads((d/"evaluation_runtime.json").read_bytes())
        targets = {x["target_id"] for x in queue}
        assert len(targets)==1
        t = targets.pop()
        structural = Counter()
        for request, job in enumerate(queue):
            run = json.loads((d/f"draw-{request:03d}.runtime.json").read_bytes())
            structural[run["outcome"]] += 1
            receipt = d/f"draw-{request:03d}/receipt.json"
            if receipt.exists():
                r = json.loads(receipt.read_bytes())["result"]
                if r.get("cif"):
                    digest = hashlib.sha256(Path(r["cif"]).read_bytes()).hexdigest()
                    assert digest == r["cif_sha256"]
        result = d/"pipeline_result.json"
        metrics = dict(target=t, requests=len(queue), native=sum(j["native_parse"] and j["status"]=="EOS" for j in queue),
                       pool_status=evaluation["status"], reasonable=0, unique=0, selected_unique=0,
                       alignn_joint=0, selected_joint=0, count_status=structural,
                       seeds=[j["sampling_seed"] for j in queue],
                       source_tapes=[j["tape_sha"] for j in queue])
        if result.exists():
            pool, = json.loads(result.read_bytes())["pools"]
            assert pool["candidates"] == len(queue) and pool["target"] == t
            original, = json.loads((d/"pools.json").read_bytes())
            samples = original["rows"]
            selected_ids = set(pool["selected_ids"])
            assert pool["reasonable_cifs"] == sum(j["valid"] for j in samples)
            assert pool["unique_reasonable"] == len({x["e3"] for x in samples if x["valid"]})
            metrics.update(reasonable=pool["reasonable_cifs"], unique=pool["unique_reasonable"],
                           selected_unique=pool["selected_unique"], alignn_joint=sum(j["joint"] for j in samples),
                           selected_joint=sum(j["joint"] for j in samples if j["id"] in selected_ids))
        rows.append(metrics)
    totals = {k:sum(r[k] for r in rows) for k in METRICS}
    run = json.loads((path/"runtime.json").read_bytes())
    assert run["pool_count"] == len(rows)
    return dict(name=path.name, totals=totals, pools=rows, evaluation_wall_s=run["end"]-run["start"],
                measured_online=(path/"generation_process.json").exists())


def bootstrap(a,b,key, reps=24000):
    rng = Random(773103)
    changes = [(x[key]-y[key],x["requests"]) for x,y in zip(a,b,strict=True)]
    def rate(items):
        return 100*sum(x for x,_ in items)/sum(n for _,n in items)
    distribution = sorted(rate(rng.choices(changes,k=len(changes))) for _ in range(reps))
    return dict(gain_pp=rate(changes),ci95_pp=[distribution[reps//40],distribution[reps-reps//40-1]],
                target_counts=[x for x,_ in changes])


def main():
    p = ArgumentParser()
    p.add_argument("out",type=Path)
    p.add_argument("arms",nargs="+",type=Path)
    a=p.parse_args()
    base,*comp = [load(path) for path in a.arms]
    per={}
    for other in comp:
        for x,y in zip(other["pools"],base["pools"],strict=True):
            assert (x["target"],x["requests"],x["seeds"],x["source_tapes"]) == (
                    y["target"],y["requests"],y["seeds"],y["source_tapes"])
        per[other["name"]]={k:bootstrap(other["pools"],base["pools"],k) for k in METRICS if k!="requests"}
    a.out.write_text(json.dumps(dict(baseline=base["name"],arms={o["name"]:o for o in (base,*comp)},
                                    paired=per, cluster="target"),indent=2)+"\n")


if __name__=="__main__":
    main()
