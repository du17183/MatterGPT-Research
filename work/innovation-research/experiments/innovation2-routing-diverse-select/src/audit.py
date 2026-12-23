"""Verify fixed three-slot delivery, charge all proposals, and compute paired throughput."""
from argparse import ArgumentParser
from collections import Counter
import importlib.util
from itertools import permutations, product
import json
from os import getpid
from pathlib import Path
from statistics import mean

from pool_selection import structure

EXP=Path(__file__).resolve().parents[1]
RAW=EXP/"raw"
spec=importlib.util.spec_from_file_location("_frozen_audit",EXP.parent/"innovation2-wave8/src/audit.py")
frozen=importlib.util.module_from_spec(spec)
spec.loader.exec_module(frozen)
BASE="fixed"
ROW_FIELDS=("request_id","status","native_parse","slices","sampling_seed","reconstruction_seed","tape_sha")


def read(path):
    return json.loads(path.read_bytes())


def row_id(row):
    return tuple(row[k] for k in ROW_FIELDS)


def inspection(rows):
    seen=set()
    counts=Counter()
    for row in rows:
        graph,components,rank=structure(row["slices"].split())
        counts["rows"]+=1
        counts["native_valid"]+=int(row["native_parse"])
        counts["native_strict_duplicates"]+=int(row["native_parse"] and graph in seen)
        counts["topology_eligible"]+=int(row["native_parse"] and components==1 and rank==3)
        if row["native_parse"]:
            seen.add(graph)
    return counts


def receipts(path,roster,case):
    out,identity=frozen.digest(path)
    out["clock"]=frozen.progress(path)
    assert read(path/"runtime.json")["arm"]=="b3"
    selected=Counter()
    proposed=Counter()
    status=Counter()
    proposals={}
    d4=0
    d4_pools=0
    cpu_s=0.
    slowest=0.
    routed_proposals={}
    for i,target in enumerate(roster):
        folder=path/f"pool_{i:03d}"
        rows=read(folder/"queue.json")
        assert len(rows)==3
        ids=[r["request_id"] for r in rows]
        assert ids==[f"{target['structure_group']}-{k}" for k in range(3)]
        selected.update(inspection(rows))
        for slot in range(3):
            r=read(folder/f"draw-{slot:03d}.runtime.json")
            assert r["request"]==ids[slot]
            status[r["outcome"]]+=1
            slowest=max(slowest,r["end"]-r["start"])
            receipt=folder/f"draw-{slot:03d}"/"receipt.json"
            if receipt.exists():
                cpu_s+=read(receipt).get("python_cpu_s",0.)
        ledger=path.with_name(path.name+"-generate")/"proposal-ledger"/f"{i:03d}.json"
        if ledger.is_file():
            raw=read(ledger)
            submitted=raw["proposals"]
            assert len(submitted) in (3,6) and len(set(raw["selected"]))==3
            routed_proposals[i]=raw["selected"]
            for slot,r in enumerate(rows):
                original=submitted[raw["selected"][slot]]
                assert r["proposal_request_id"]==original["request_id"]
                assert original["kept_slot"]==slot
                assert row_id(dict(r,request_id=original["request_id"]))==row_id(original)
        else:
            submitted=rows
        for k,r in enumerate(submitted):
            assert r["target_id"]==target["structure_group"]
            assert r["seed"]==case["weights"] and r["sampling_seed"]==case["seed"]+i
            assert r["request_id"]==f"{target['structure_group']}-{k}"
            assert r["reconstruction_seed"]==case["seed"]+i+k
        proposed.update(inspection(submitted))
        proposals[i]=submitted
        final=folder/"pipeline_result.json"
        if final.exists():
            f=read(final)["pools"]
            d4+=sum(x["selected_unique"] for x in f)
            d4_pools+=1
    assert out["clock"]["logical_requests"]==3*len(roster) and len(out["pools"])==len(roster)
    out["completed_D4_pools"]=d4_pools
    out["d4_unique"]=d4
    out["reconstruction_cpu_s"]=cpu_s
    out["slowest_wall_service_s"]=slowest
    out["routed_proposals"]=routed_proposals
    out["proposal"]=dict(proposed)
    out["selected"]=dict(selected)
    out["p96_outcomes"]=dict(status)
    out["reasonable_before_dedup"]=sum(p["reasonable"] for p in out["pools"])
    out["duplicate_reasonable"]=out["reasonable_before_dedup"]-out["reasonable_unique"]
    out["gpu_seconds"]=sum(x["wall_s"] for x in read(path.with_name(path.name+"-generate")/"results.json")["measurements"])
    return out,identity,proposals


def check_paired_proposals(comparisons):
    baseline=comparisons[BASE][2]
    for arm,(_,_,slots) in comparisons.items():
        for i,original in baseline.items():
            wide=slots[i]
            assert [r["tape_sha"] for r in original]==[r["tape_sha"] for r in wide[:3]],(arm,i)
    for first,second in (("s0n6g0","s0n6g1"),("native6","s0n6g1"),("s1n6g0","s1n6g1"),
                         ("s1n6g1","diversity")):
        if first in comparisons and second in comparisons:
            x,y=(comparisons[n][2] for n in (first,second))
            assert all([row_id(r) for r in x[i]]==[row_id(r) for r in y[i]] for i in x),(first,second)


CELLS={
    frozenset(): "fixed",
    frozenset("S"): "s1n3",
    frozenset("R"): "s0n6g0",
    frozenset("SR"): "s1n6g0",
    frozenset("RG"): "s0n6g1",
    frozenset("SRG"): "s1n6g1",
}


def decompose(stats, metric):
    present={f:[] for f in "SRG"}
    for order in permutations("SRG"):
        if order.index("G")<order.index("R"):
            continue
        tracked=frozenset()
        for feature in order:
            old=stats[CELLS[tracked]][metric]
            tracked=tracked|{feature}
            present[feature].append(stats[CELLS[tracked]][metric]-old)
    total={k:mean(v) for k,v in present.items()}
    assert abs(sum(total.values())-stats["s1n6g1"][metric]+stats["fixed"][metric])<1e-7
    return total


def check_one(phase,config):
    blocks={}
    for group,case in config["cohorts"].items():
        paths={arm:RAW/f"{phase}-{group}-{arm}" for arm in case["order"]}
        if not all((r/"startup_schedule.json").is_file() and (r/"runtime.json").is_file() for r in paths.values()):
            continue
        roster=read(EXP/"config"/f"roster-{group}.json")
        assert len(roster)==config["targets_per_block"]
        comparisons={arm:receipts(path,roster,case) for arm,path in paths.items()}
        check_paired_proposals(comparisons)
        stats={a:s[0] for a,s in comparisons.items()}
        assert all(s["clock"]["weights"]==stats[BASE]["clock"]["weights"] for s in stats.values())
        assert all(s["proposal"]["rows"]==(3 if arm in (BASE,"s1n3") else 6)*len(roster)
                   for arm,s in stats.items())
        baseline=stats[BASE]
        gains={arm:100*(s["cifs_min"]/baseline["cifs_min"]-1) if baseline["reasonable_unique"] else None
               for arm,s in stats.items() if arm!=BASE}
        stage_complete=all(p["end_state"] in frozen.TERMINAL for s in stats.values() for p in s["pools"])
        passes={arm:stage_complete and gain is not None and gain>=10 for arm,gain in gains.items()}
        blocks[group]=dict(stats=stats,throughput_gain_pct=gains,complete=stage_complete,passes=passes)
        if phase=="independent":
            x=stats["s1n6g1"]["routed_proposals"]
            y=stats["diversity"]["routed_proposals"]
            assert x.keys()==y.keys()
            blocks[group]["diversity_route_changes"]=sum(len(set(x[i])-set(y[i])) for i in x)
        if phase=="ablation":
            blocks[group]["effects"]={metric:decompose(stats,metric)
                for metric in ("cifs_min","d4_unique","total_s")}
        print(group,{a:(round(z["total_s"],2),z["reasonable_unique"],z["d4_unique"])
                     for a,z in stats.items()},{a:round(v,2) if v is not None else None for a,v in gains.items()},
              flush=True)
    return blocks


def paired_effect(blocks,arm):
    paired=[(b["stats"][BASE]["total_s"],b["stats"][BASE]["reasonable_unique"],
             b["stats"][arm]["total_s"],b["stats"][arm]["reasonable_unique"]) for b in blocks]
    rates=[]
    for res in product(paired,repeat=len(paired)):
        tb,qb,tc,qc=map(sum,zip(*res))
        if qb and tc:
            rates.append(100*(qc*tb/(qb*tc)-1))
    rates.sort()
    return dict(block_mean_pct=mean(b["throughput_gain_pct"][arm] for b in blocks),
                min_block_pct=min(b["throughput_gain_pct"][arm] for b in blocks),
                bootstrap_ci=[rates[int((len(rates)-1)*p)] for p in (.025,.975)])


def audit(phase):
    config=read(EXP/"config"/f"{phase}.json")
    blocks=check_one(phase,config)
    complete=len(blocks)==len(config["cohorts"])
    report=dict(phase=phase,blocks=blocks,complete=complete)
    if blocks:
        arms=next(iter(blocks.values()))["stats"]
        totals={}
        for arm in arms:
            s=[b["stats"][arm] for b in blocks.values()]
            total={key:sum(x[key] for x in s) for key in
                   ("total_s","reasonable_before_dedup","reasonable_unique","duplicate_reasonable","d4_unique","gpu_seconds",
                    "reconstruction_cpu_s")}
            total["cifs_min"]=60*total["reasonable_unique"]/total["total_s"]
            for key in ("proposal","selected","p96_outcomes"):
                counts=Counter()
                for x in s:
                    counts.update(x[key])
                total[key]=dict(counts)
            totals[arm]=total
        report["totals"]=totals
        if complete and totals[BASE]["reasonable_unique"]:
            report["effects"]={arm:dict(**paired_effect(list(blocks.values()),arm),
                pooled_pct=100*(totals[arm]["cifs_min"]/totals[BASE]["cifs_min"]-1))
                for arm in totals if arm!=BASE}
            report["passes"]={arm:all(b["passes"][arm] for b in blocks.values())
                              for arm in totals if arm!=BASE}
            if phase=="independent":
                report["diversity_route_changes"]=sum(b["diversity_route_changes"] for b in blocks.values())
            if phase=="ablation":
                report["decomposition"]={metric:decompose(totals,metric)
                    for metric in ("cifs_min","d4_unique","total_s")}
                report["conditional_graph_gain_cifs_min"]={
                    "with_prefix":totals["s1n6g1"]["cifs_min"]-totals["s1n6g0"]["cifs_min"],
                    "without_prefix":totals["s0n6g1"]["cifs_min"]-totals["s0n6g0"]["cifs_min"]}
                report["rank_effect_cifs_min_no_prefix"]=totals["s0n6g0"]["cifs_min"]-totals["native6"]["cifs_min"]
    target=RAW/f"{phase}-audit.json"
    tmp=target.with_suffix(f".{getpid()}.tmp")
    tmp.write_text(json.dumps(report,indent=2)+"\n")
    tmp.replace(target)


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("phase",choices=("ablation","independent"))
    audit(parser.parse_args().phase)
