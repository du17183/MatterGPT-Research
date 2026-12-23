"""Verify fixed three-slot delivery, charge all proposals, and compute paired throughput."""
from argparse import ArgumentParser
from collections import Counter
import importlib.util
from itertools import product
import json
from os import getpid
from pathlib import Path
from statistics import mean

from pool_selection import structure
from canonical_voltage import canonical

EXP=Path(__file__).resolve().parents[1]
RAW=EXP/"raw"
spec=importlib.util.spec_from_file_location("_frozen_audit",EXP.parent/"innovation2-wave8/src/audit.py")
frozen=importlib.util.module_from_spec(spec)
spec.loader.exec_module(frozen)
BASE=("fenced","shared","fixed")
ROW_FIELDS=("request_id","status","native_parse","slices","sampling_seed","reconstruction_seed","tape_sha")


def read(path):
    return json.loads(path.read_bytes())


def row_id(row):
    return tuple(row[k] for k in ROW_FIELDS)


def inspection(rows):
    seen=set()
    equivalent=set()
    counts=Counter()
    for row in rows:
        graph,components,rank=structure(row["slices"].split())
        counts["rows"]+=1
        counts["native_valid"]+=int(row["native_parse"])
        counts["native_strict_duplicates"]+=int(row["native_parse"] and graph in seen)
        counts["topology_eligible"]+=int(row["native_parse"] and components==1 and rank==3)
        if row["native_parse"]:
            routed_key=canonical(graph) if components==1 and rank==3 else graph
            counts["native_routing_key_duplicates"]+=int(routed_key in equivalent)
            equivalent.add(routed_key)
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
        ledger=path.with_name(path.name+"-generate")/"proposal-ledger"/f"{i:03d}.json"
        if ledger.is_file():
            raw=read(ledger)
            submitted=raw["proposals"]
            assert len(submitted)==6 and len(set(raw["selected"]))==3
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
    out["proposal"]=dict(proposed)
    out["selected"]=dict(selected)
    out["p96_outcomes"]=dict(status)
    out["reasonable_before_dedup"]=sum(p["reasonable"] for p in out["pools"])
    out["duplicate_reasonable"]=out["reasonable_before_dedup"]-out["reasonable_unique"]
    out["gpu_seconds"]=sum(x["wall_s"] for x in read(path.with_name(path.name+"-generate")/"results.json")["measurements"])
    return out,identity,proposals


def check_baselines(comparisons,raww):
    base=comparisons["shared"]
    for arm in ("fenced","fixed"):
        ref=comparisons[arm]
        match=frozen.compare(ref[1],base[1])
        assert all(match[k] for k in ("new_requests","geometry","proxy","d4")),match
        assert frozen.optimizer(raww[arm])==frozen.optimizer(raww["shared"])


def check_paired_proposals(comparisons):
    match=comparisons["fixed"][2]
    for arm,(_,_,slots) in comparisons.items():
        for i,original in match.items():
            wide=slots[i]
            assert [r["tape_sha"] for r in original]==[r["tape_sha"] for r in wide[:3]],(arm,i)
    if "matched6" not in comparisons:
        return
    matched=comparisons["matched6"][2]
    reserve=comparisons["reserve6"][2]
    assert all([row_id(r) for r in matched[i]]==[row_id(r) for r in reserve[i]] for i in matched)
    proposed=comparisons["proposed"][2]
    assert all([r["tape_sha"] for r in matched[i]]==[r["tape_sha"] for r in proposed[i]] for i in matched)


def check_one(phase,config):
    blocks={}
    for group,case in config["cohorts"].items():
        paths={arm:RAW/f"{phase}-{group}-{arm}" for arm in case["order"]}
        if not all((r/"startup_schedule.json").is_file() and (r/"runtime.json").is_file() for r in paths.values()):
            continue
        roster=read(EXP/"config"/f"roster-{group}.json")
        assert len(roster)==config["targets_per_block"]
        comparisons={arm:receipts(path,roster,case) for arm,path in paths.items()}
        check_baselines(comparisons,paths)
        check_paired_proposals(comparisons)
        stats={a:s[0] for a,s in comparisons.items()}
        assert all(s["clock"]["weights"]==stats["shared"]["clock"]["weights"] for s in stats.values())
        assert all(s["proposal"]["rows"]==(3 if arm in BASE else 6)*len(roster)
                   for arm,s in stats.items())
        primary=stats["proposed"]
        gains={arm:100*(primary["cifs_min"]/s["cifs_min"]-1) if s["reasonable_unique"] else None
               for arm,s in stats.items() if arm!="proposed"}
        stage_complete=all(p["end_state"] in frozen.TERMINAL for s in stats.values() for p in s["pools"])
        endpoint_counts={arm:{"d4_unique":primary["d4_unique"]-s["d4_unique"],
                             "reasonable_unique":primary["reasonable_unique"]-s["reasonable_unique"]}
                         for arm,s in stats.items() if arm!="proposed"}
        dual=stage_complete and all(gains[b] is not None and gains[b]>=10 for b in ("fenced","shared"))
        ok=dual and gains["fixed"] is not None and gains["fixed"]>=10
        blocks[group]=dict(stats=stats,throughput_gain_pct=gains,endorsement=ok,dual_10=dual,
                           complete=stage_complete,endpoint_delta=endpoint_counts)
        print(group,{arm:(round(z["total_s"],2),z["reasonable_unique"],z["d4_unique"],
                          z["duplicate_reasonable"],z["proposal"]["native_valid"]) for arm,z in stats.items()},
              {a:round(v,2) if v is not None else None for a,v in gains.items()},ok,flush=True)
    return blocks


def paired_effect(blocks,arm):
    paired=[(b["stats"][arm]["total_s"],b["stats"][arm]["reasonable_unique"],
             b["stats"]["proposed"]["total_s"],b["stats"]["proposed"]["reasonable_unique"]) for b in blocks]
    rates=[]
    for res in product(paired,repeat=len(paired)):
        tb,qb,tc,qc=map(sum,zip(*res))
        if qb and tc:
            rates.append(100*(qc*tb/(qb*tc)-1))
    rates.sort()
    return dict(block_mean_pct=mean(b["throughput_gain_pct"][arm] for b in blocks),
                bootstrap_ci=[rates[int((len(rates)-1)*p)] for p in (.025,.975)])


def audit(phase):
    config=read(EXP/"config"/f"{phase}.json")
    blocks=check_one(phase,config)
    complete=len(blocks)==len(config["cohorts"])
    passed=complete and all(b["endorsement"] for b in blocks.values())
    report=dict(phase=phase,blocks=blocks,complete=complete,passes=passed,
                passes_user_dual=complete and all(b["dual_10"] for b in blocks.values()))
    if blocks:
        arms=next(iter(blocks.values()))["stats"]
        totals={}
        for arm in arms:
            s=[b["stats"][arm] for b in blocks.values()]
            total={key:sum(x[key] for x in s) for key in
                   ("total_s","reasonable_before_dedup","reasonable_unique","duplicate_reasonable","d4_unique","gpu_seconds")}
            total["cifs_min"]=60*total["reasonable_unique"]/total["total_s"]
            for key in ("proposal","selected","p96_outcomes"):
                counts=Counter()
                for x in s:
                    counts.update(x[key])
                total[key]=dict(counts)
            totals[arm]=total
        report["totals"]=totals
        if complete and all(total["reasonable_unique"] for total in totals.values()):
            report["effects"]={arm:dict(**paired_effect(list(blocks.values()),arm),
                pooled_pct=100*(totals["proposed"]["cifs_min"]/totals[arm]["cifs_min"]-1))
                for arm in totals if arm!="proposed"}
    target=RAW/f"{phase}-audit.json"
    tmp=target.with_suffix(f".{getpid()}.tmp")
    tmp.write_text(json.dumps(report,indent=2)+"\n")
    tmp.replace(target)


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("phase",choices=("development","independent"))
    audit(parser.parse_args().phase)
