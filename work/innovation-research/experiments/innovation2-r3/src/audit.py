"""Audit exact parity, independent throughput and factorial wall-time attribution."""
from argparse import ArgumentParser
from itertools import permutations,product
import importlib.util
import json
import math
import os
from pathlib import Path
from statistics import mean
import sys

legacy=Path(__file__).resolve().parents[2]/"innovation2-wave8/src/audit.py"
spec=importlib.util.spec_from_file_location("_wave8_audit",legacy)
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
compare_block=mod.compare_block

BASE=("fenced","shared")
FACTORS=("t","v","a")


def subset_to_arm(features):
    return "".join(k+str(int(k in features)) for k in FACTORS)


def attribution(times):
    last=subset_to_arm(FACTORS)
    start=subset_to_arm(())
    marginals={k:[] for k in FACTORS}
    for order in permutations(FACTORS):
        active=set()
        for k in order:
            left=subset_to_arm(active)
            active.add(k)
            marginals[k].append(times[left]-times[subset_to_arm(active)])
    result={name:dict(shapley_s=mean(values),
            removal_s=times[subset_to_arm(set(FACTORS)-{name})]-times[last],
            removal_relative_throughput_pct=100*(times[subset_to_arm(set(FACTORS)-{name})]/times[last]-1),
            marginal_range_s=[min(values),max(values)]) for name,values in marginals.items()}
    assert math.isclose(sum(x["shapley_s"] for x in result.values()),times[start]-times[last],abs_tol=1e-8)
    return dict(factors=result,total_s=times[start]-times[last],
                streaming_only_s=times["sync"]-times[last],
                streaming_only_pct=100*(times["sync"]/times[last]-1))


def bootstrap_ci(blocks,baseline,candidate):
    pairs=[(b["arms"][baseline]["total_s"],b["arms"][candidate]["total_s"]) for b in blocks]
    distribution=sorted(100*(sum(q[0] for q in sampled)/sum(q[1] for q in sampled)-1)
                        for sampled in product(pairs,repeat=len(pairs)))
    return [distribution[int((len(distribution)-1)*q)] for q in (.025,.975)]


def main():
    p=ArgumentParser()
    p.add_argument("phase",choices=("confirm","refined","ablation","pilot","cost","cost-ablation","cost-dev"))
    args=p.parse_args()
    wave=Path(__file__).resolve().parents[1]
    config_name={"confirm":"confirmation","refined":"confirmation-refined",
                 "ablation":"ablation","pilot":"ablation-pilot",
                 "cost":"cost-confirmation","cost-ablation":"cost-ablation","cost-dev":"cost-development"}[args.phase]
    config=json.loads((wave/"config"/(config_name+".json")).read_bytes())
    raw=wave/"raw"
    output={}
    confirm=args.phase in ("confirm","refined","cost")
    ablation=args.phase in ("ablation","cost-ablation")
    diagnostic=args.phase=="cost-dev"
    candidate={"confirm":"split","refined":"readiness","cost":"cost","cost-dev":"cost"}.get(args.phase,"t1v1a1")
    for name,case in config["cohorts"].items():
        paths={arm:raw/f"{args.phase}-{name}-{arm}" for arm in case["order"]}
        if diagnostic:
            paths.update({arm:raw/f"refined-{name}-{arm}" for arm in ("fenced","shared","readiness")})
        if any(not (d/"startup_schedule.json").is_file() or not (d/"runtime.json").is_file() for d in paths.values()):
            continue
        result=compare_block(paths,candidate,config["targets_per_block"],3,10 if confirm else -100)
        # Compare the observed seeds with the sealed roster and sampling stream.
        roster=json.loads((wave/"config"/f"roster-{name}.json").read_bytes())
        for arm,path in paths.items():
            selected=0
            for index,target in enumerate(roster):
                folder=path/f"pool_{index:03d}"
                entries=json.loads((folder/"queue.json").read_bytes())
                assert len(entries)==3 and all(row["target_id"]==target["structure_group"] and
                    row["seed"]==case["weights"] and row["sampling_seed"]==case["seed"]+index
                    for row in entries),(name,arm,index)
                final=folder/"pipeline_result.json"
                if final.exists():
                    selected+=sum(pool["selected_unique"] for pool in json.loads(final.read_bytes())["pools"])
            result["arms"][arm]["d4_selected_unique"]=selected
        if ablation:
            result["attribution"]=attribution({arm:d["total_s"] for arm,d in result["arms"].items()})
            result["first_publication_attribution"]=attribution({
                arm:d["timeline"]["first_publication_s"] for arm,d in result["arms"].items()})
        print(name,result["complete"],result["parity_ok"],"gate",result["passes"],
            {arm:(round(d["total_s"],3),d["reasonable_unique"]) for arm,d in result["arms"].items()},
            {arm:round(v,2) if v is not None else None for arm,v in result["changes_pct"].items()},flush=True)
        output[name]=result
    completion=len(output)==len(config["cohorts"])
    stats=dict(phase=args.phase,expected=len(config["cohorts"]),blocks=output,complete=completion,
               passes=completion and all(d["passes"] for d in output.values()))
    if output and (confirm or ablation or diagnostic):
        names=next(iter(output.values()))["arms"]
        totals={k:dict(seconds=sum(x["arms"][k]["total_s"] for x in output.values()),
                     reasonable_unique=sum(x["arms"][k]["reasonable_unique"] for x in output.values()),
                     d4_selected_unique=sum(x["arms"][k]["d4_selected_unique"] for x in output.values()))
                 for k in names}
        for d in totals.values():
            d["cifs_min"]=60*d["reasonable_unique"]/d["seconds"]
        stats["totals"]=totals
        if confirm:
            stats["effects"]={
                arm:dict(min_pct=min(x["changes_pct"][arm] for x in output.values()),
                    max_pct=max(x["changes_pct"][arm] for x in output.values()),
                    pooled_pct=100*(totals[candidate]["cifs_min"]/totals[arm]["cifs_min"]-1),
                    block_bootstrap_ci_pct=bootstrap_ci(list(output.values()),arm,candidate)) for arm in BASE}
        elif ablation:
            stats["pooled_attribution"]=attribution({arm:d["seconds"] for arm,d in totals.items()})
            stats["pooled_first_publication_attribution"]=attribution({
                arm:sum(b["arms"][arm]["timeline"]["first_publication_s"] for b in output.values())
                for arm in totals})
    if diagnostic:
        stats["independent_acceptance"]=False
    final=raw/f"{args.phase}-audit.json"
    tmp=raw/f".{args.phase}-audit-{os.getpid()}.tmp"
    tmp.write_text(json.dumps(stats,indent=2)+"\n")
    tmp.replace(final)


if __name__=="__main__":
    main()
