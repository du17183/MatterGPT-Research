"""Summarize the widened scan, isolated overflow test, and complete-pipeline bound."""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import statistics
import sys

import numpy as np


def choose_interval(by_composition):
    rng=np.random.default_rng(48099902)
    a=np.array(list(by_composition.values()))
    sample=rng.integers(len(a),size=(10000,len(a)))
    return np.quantile(np.median(a[sample],axis=1),[.025,.975]).tolist()


def summarize(path,reference):
    rows=list(csv.DictReader((path/"metrics.csv").open()))
    pools=defaultdict(list)
    by={}
    columns=("id","rng_sha256","status","output_sha256")
    for r in rows:
        identity=(int(r["pool"]),int(r["repeat"]),r["mode"])
        k,j,arm=identity
        key=f"{k:02d}-late-{r['budget_mib']}-{j}"
        paired=json.loads((path/f"{key}-{reference}.json").read_bytes())
        observed=json.loads((path/f"{key}-{arm}.json").read_bytes())
        assert int(r["requests"])==len(observed)==len(paired)
        agree=sum(all(a[x]==b[x] for x in columns) for a,b in zip(paired,observed,strict=True))
        assert agree==int(r["paired_equal"]) and agree==len(observed)
        assert len({x["id"] for x in observed})==len(observed) and all(x["status"]!="KV_OVERFLOW" for x in observed)
        assert sum(o["native"] for o in observed)==int(r["native"])
        assert all(sha256(o["slices"].encode()).hexdigest()==o["output_sha256"] for o in observed)
        assert int(r["peak_allocated_kv_bytes"])<=2**20*int(r["budget_mib"])
        by[identity]=r
        pools[arm].append(r)
    assert all(len(v)==33 for v in pools.values())
    arms={}
    for a,v in pools.items():
        arms[a]=dict(rounds=len(v),requests=sum(int(r["requests"]) for r in v),paired=sum(int(r["paired_equal"]) for r in v),
            native=sum(int(r["native"]) for r in v),single_batch_rounds=sum(int(r["batches"])==1 for r in v),
            fallback_rounds=sum(int(r["fallbacks"]) for r in v),batches=sum(int(r["batches"]) for r in v),
            n_retried=sum(int(r.get("retry_requests",0)) for r in v) if "retry_requests" in v[0] else None)
    comparisons={}
    for a in pools:
        if a==reference:
            continue
        ratio={p:statistics.median(float(by[p,j,reference]["wall_s"])/float(by[p,j,a]["wall_s"]) for j in range(3))
               for p in range(11)}
        comparisons[a]=dict(baseline=reference,median_ratio=statistics.median(ratio.values()),bootstrap_95=choose_interval(ratio),
                            faster_compositions=sum(v>1 for v in ratio.values()),composition_ratio=ratio)
    irreducible={}
    for p in range(11):
        row=by[p,0,reference]
        token_count=int(row['prefix'])+1
        # 2 streams * 8 layers * 2 K/V * 512 hidden components * 4 bytes.
        exclusive_bytes=2*8*2*512*4*token_count
        cap=int(row["budget_mib"])*2**20
        logical=int(row["requests"])
        irreducible[p]=dict(prompt_kv_positions=token_count,exclusive_prefix_only_mib=exclusive_bytes*logical/2**20,
                             max_exclusive_same_prompt_requests=min(logical,cap//exclusive_bytes))
    return dict(arms=arms,comparisons=comparisons,exclusive_prefix_bound=irreducible)


def main():
    root=Path(sys.argv[1])
    raw=root/"raw"
    primary=summarize(raw/"007-grid49-capacity","elastic_branch")
    result={"capacity_exploration":primary}
    active=raw/"007-grid49-overflow"
    if (active/"scope.json").is_file():
        comparison=summarize(active,"elastic_branch")
        lookup={(int(r["pool"]),int(r["repeat"]),r["mode"]):r
                for r in csv.DictReader((active/"metrics.csv").open())}
        shared_with_same_overflow={k:statistics.median(
            float(lookup[k,j,"selective_elastic_branch"]["wall_s"])/
            float(lookup[k,j,"selective_elastic_compact_prefix"]["wall_s"]) for j in range(3))
            for k in range(11)}
        comparison["both_rerun_unfinished"]=dict(
            median_ratio=statistics.median(shared_with_same_overflow.values()),
            bootstrap_95=choose_interval(shared_with_same_overflow),
            faster_compositions=sum(v>1 for v in shared_with_same_overflow.values()),
            composition_ratio=shared_with_same_overflow)
        tail_ratios=defaultdict(list)
        for k,j,m in lookup:
            if m=="elastic_compact_prefix" and int(lookup[k,j,m]["fallbacks"]):
                before=float(lookup[k,j,m]["wall_s"])
                after=float(lookup[k,j,"selective_elastic_compact_prefix"]["wall_s"])
                tail_ratios[k].append(before/after)
        affected={k:statistics.median(v) for k,v in tail_ratios.items()}
        comparison["overflow_subgroup"]=dict(rounds=sum(map(len,tail_ratios.values())),
            compositions=len(affected),median_of_per_composition_speedup=statistics.median(affected.values()) if affected else None)
        result["overflow_exploration"]=comparison
    live=json.loads((root/"reports/live_evidence.json").read_bytes())["dense-barrier"]
    disk=raw/"live-dense-barrier-corrected"
    proc=json.loads((disk/"generation_process.json").read_bytes())
    gput=sum(p["generate_s"] for p in live["pools"])
    actual=live["total_s"]
    outside=[]
    for p in disk.glob("pool_*/draw-*.runtime.json"):
        t=json.loads(p.read_bytes())
        receipt=json.loads((p.parent/p.name.removesuffix(".runtime.json")/"receipt.json").read_bytes())
        outside.append(t["end"]-t["start"]-receipt["full_wall_s"])
    result["fixed_online_gate"]=dict(wall_s=actual,generation_s=gput,best_case_only_remove_generation=actual/(actual-gput),
        start_to_generator_exit_s=proc["end"]-proc["start"],wall_for_ten_percent_throughput=actual/1.1,
        time_saving_needed=actual-actual/1.1,p96_outer_minus_inner_median_s=statistics.median(outside))
    (root/"followup/rescue_evidence.json").write_text(json.dumps(result,indent=2)+"\n")


if __name__=="__main__":
    main()
