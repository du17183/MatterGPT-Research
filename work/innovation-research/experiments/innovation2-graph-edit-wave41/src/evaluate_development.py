"""Score W41 with the archived timing/D4 logic and bidirectional frozen E3."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from csv import DictWriter
from functools import lru_cache
from itertools import combinations
from hashlib import sha256
import sys

import numpy as np
from pymatgen.core import Structure

from periodic import EXPS,ROOT,REF,Graph,c2,read,save
sys.path[:0]=[str(EXPS/"innovation2-cross-wave37/src"),
             str(REF/"archive/project/experiments/P65_evaluation_reliability_audit/src")]
from audit_live import reference
from reference65 import matcher,pair

ARMS=("a0","a1","a2","a3","fixed")


@lru_cache(maxsize=256)
def cif(path):
    return Structure.from_file(path)


def keyed_rows(run,pool):
    path=run/f"pool_{pool:03d}"
    if not (path/"pipeline_result.json").exists():
        return [],[]
    result=read(path/"pipeline_result.json")["pools"][0]
    selected=set(result["selected_ids"])
    panel=read(path/"pools.json")[0]
    alive=[r for r in panel["rows"] if r["valid"] and r["id"] in selected]
    unique={}
    for r in alive:
        unique.setdefault(r["e3"],r)
    assert len(unique)==result["selected_unique"]
    return alive,list(unique.values())


@lru_cache(maxsize=1)
def cached_matcher():
    return matcher()


def match_job(job):
    group,seed,pool,base,arm,left,right=job
    alive0,reps0=keyed_rows(left,pool)
    alive1,reps1=keyed_rows(right,pool)
    matches={}
    for a in alive0:
        for b in alive1:
            try:
                same,ambiguous=(True,False) if a.get("geom_sha") and a["geom_sha"]==b.get("geom_sha") else pair(cached_matcher(),cif(a["cif"]),cif(b["cif"]))
                status="UNKNOWN" if ambiguous else "MATCH" if same else "DIFFERENT"
            except (OSError,ValueError):
                status="UNKNOWN"
            matches[a["id"],b["id"]]=status
    def independent(rep,all_other,index):
        statuses=[matches[(row["id"],rep["id"]) if index==1 else (rep["id"],row["id"])] for row in all_other]
        return "NEW" if all(x=="DIFFERENT" for x in statuses) else "MATCH" if "MATCH" in statuses else "UNKNOWN"
    novel={r["id"]:independent(r,alive0,1) for r in reps1}
    lost={r["id"]:independent(r,alive1,0) for r in reps0}
    edited_ids={r["request_id"] for r in read(right/f"pool_{pool:03d}"/"queue.json") if r.get("edited",False)}
    return dict(group=group,seed=seed,pool=pool,base=base,arm=arm,novel=novel,lost=lost,
                novel_edited=[i for i,s in novel.items() if s=="NEW" and i in edited_ids],
                pairs=[(a,b,v) for (a,b),v in matches.items()])


def pool_stats(path,ledger,measure,arm,start):
    proposals=ledger["proposals"]
    queue=read(path/"queue.json")
    requests=sorted(path.glob("draw-*.runtime.json"))
    assert len(queue)==len(requests)==3 and len(proposals)==(3 if arm=="fixed" else 6)
    for row in proposals:
        if row["status"]=="EOS":
            assert c2(row["slices"],forced_initial=True)
    graphs=[Graph.parse(r["slices"]).quotient() for r in proposals if r["native_parse"]]
    observation=reference.score(path)
    quality=read(path/"pools.json")[0] if (path/"pools.json").exists() else None
    d4=read(path/"evaluation_runtime.json")
    valid_ids=[i for i,r in enumerate(quality["rows"]) if r["valid"]] if quality else []
    distance_values=[quality["distance"][i][j] for i,j in combinations(valid_ids,2)
                     if type(quality["distance"][i][j]) in (int,float) and np.isfinite(quality["distance"][i][j])]
    attempts=measure.get("editor_attempts",[])
    if arm in ("a2","a3"):
        assert len(attempts)==2 and measure["full_proposals"]==4
        for r in attempts:
            i,j=r["source"],r["destination"]
            assert j==i+4
            source=proposals[i]
            target=proposals[j]
            assert target["edited"]==r["accepted"]
            if r["accepted"]:
                g0,g1=map(lambda x:Graph.parse(x["slices"]),(source,target))
                assert g0.nodes==g1.nodes and len(g0.edges)==len(g1.edges)
                assert sum(a!=b for a,b in zip(g0.edges,g1.edges,strict=True))==1
                assert g0.quotient()!=g1.quotient()
            else:
                assert target["slices"]==source["slices"]
    return dict(target=queue[0]["target_id"],candidates=len(proposals),b3=len(requests),reasonable=observation["valid"],
                unique=observation["unique"],all_three=int(observation["unique"]==3),joint_unique=observation["joint"],
                graph_native=len(graphs),graph_duplicates=len(graphs)-len(set(graphs)),
                eform_hits=sum(quality["rows"][i]["eform_hit"] for i in valid_ids) if quality else 0,
                gap_hits=sum(quality["rows"][i]["gap_hit"] for i in valid_ids) if quality else 0,
                distance_sum=sum(distance_values),distance_n=len(distance_values),
                generated_tokens=sum(x["forward"] for x in proposals),
                main_forward_batches=1+next(i for i,w in enumerate(proposals[0]["slices"].split()) if w.isdecimal())+2+8*measure["launches"],
                prefix_refill_calls=measure.get("extra_prefix_forward_calls",0),
                editor_attempts=len(attempts),editor_accepted=sum(r["accepted"] for r in attempts),
                editor_b3=sum(x.get("edited",False) for x in queue),
                editor_batches=measure.get("editor_forward_batches",0),
                editor_inference_s=measure.get("editor_content_seconds",0.),
                editor_total_s=measure.get("editor_total_seconds",0.),
                generation_s=measure["wall_s"],startup_capture_s=measure["capture_s"],
                b3_worker_s=sum(read(x)["end"]-read(x)["start"] for x in requests),
                evaluation_s=d4["d4"]["end"]-d4["d4"]["start"] if observation["end"] is not None else 0.0,
                last_d4_s=d4["d4"]["end"]-start if observation["end"] is not None else None)


def bootstrap(rows, a, b):
    data=defaultdict(Counter)
    for r in rows:
        data[r["target"]][r["arm"]]+=r["unique"]
    counts=np.array([[case[a],case[b]] for case in data.values()])
    idx=np.random.default_rng(410091).integers(0,len(counts),(20000,len(counts)))
    num,den=counts[idx].sum(axis=1).T
    return dict(absolute=np.quantile(num-den,[.025,.975]).tolist(),
                relative_pct=(100*np.quantile(num/den-1,[.025,.975])).tolist())


def main():
    tag=sys.argv[1] if len(sys.argv)>1 else "live"
    roster=read(ROOT/"config/live-seal.json")["rosters"]
    assert len(roster)==3
    rows=[]
    runs=[]
    jobs=[]
    weights=read(EXPS/"innovation2-q08/raw/probability.json")["checkpoints"]
    for group,g in roster.items():
        assert sha256((ROOT/"config"/f"roster-{group}.json").read_bytes()).hexdigest()==g["sha256"]
        for seed_index,seed in enumerate(g["seeds"]):
            roots={arm:ROOT/"raw"/f"{tag}-{group}-s{seed}-{arm}" for arm in ARMS}
            by_arm={}
            for arm,run in roots.items():
                result,gen,stats=reference.arm_scores(run)
                assert read(gen/"results.json")["weights"]==weights[str(g["checkpoint"])]
                clock=read(run/"runtime.json")["start"]
                assert len(stats)==g["count"]==8
                by_arm[arm]=[]
                for i,measure in enumerate(stats):
                    path=run/f"pool_{i:03d}"
                    ledger=dict(proposals=read(path/"queue.json")) if arm=="fixed" else read(gen/"proposal-ledger"/f"{i:03d}.json")
                    by_arm[arm].append(ledger["proposals"])
                    r=pool_stats(path,ledger,measure,arm,clock)
                    rows.append(dict(group=group,seed_index=seed_index,seed=seed,pool=i,arm=arm,**r))
                assert sum(x["unique"] for x in rows[-8:])==result["unique"]
                best_clock=max(r["last_d4_s"] for r in rows[-8:] if r["last_d4_s"] is not None)
                assert 0 <= best_clock-result["seconds"] < .1
                runs.append(dict(group=group,seed_index=seed_index,seed=seed,arm=arm,
                                 unique=result["unique"],valid=result["valid"],joint=result["joint"],
                                 seconds=best_clock,throughput=60*result["unique"]/best_clock,
                                 delivery_timestamp_seconds=result["seconds"]))
            for i in range(8):
                assert reference.compact_trace(by_arm["a2"][i][:4])==reference.compact_trace(by_arm["a3"][i][:4])
                for base in ("a0","a1","a2"):
                    jobs.append((group,seed,i,base,"a3",roots[base],roots["a3"]))
    assert len(runs)==30 and len(rows)==240 and sum(x["b3"] for x in rows)==720
    with (ROOT/"reports/W41F_Per_Composition.csv").open("w",newline="") as f:
        writer=DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with ProcessPoolExecutor(max_workers=4) as workers:
        matched=list(workers.map(match_job,jobs,chunksize=6))
    cross=defaultdict(Counter)
    for t in matched:
        cross[t["base"]]["new"]+=list(t["novel"].values()).count("NEW")
        cross[t["base"]]["new_from_edited_slots"]+=len(t["novel_edited"])
        cross[t["base"]]["lost"]+=list(t["lost"].values()).count("NEW")
        cross[t["base"]]["unknown"]+=list(t["novel"].values()).count("UNKNOWN")+list(t["lost"].values()).count("UNKNOWN")
    save(ROOT/"raw/cross-arm-results.json",dict(summary=cross,per_pool=matched))
    def totals(arm, seed=None):
        panel=[r for r in rows if r["arm"]==arm and (seed is None or r["seed_index"]==seed)]
        out={k:sum(r[k] for r in panel) for k in panel[0] if k not in ("arm","group","seed","target","seed_index","pool","last_d4_s")}
        seconds=sum(r["seconds"] for r in runs if r["arm"]==arm and (seed is None or r["seed_index"]==seed))
        out.update(seconds=seconds,throughput=60*out["unique"]/seconds,
                   rate=out["unique"]/out["b3"],full_rate=out["all_three"]/len(panel),
                   eform_rate=out["eform_hits"]/max(1,out["reasonable"]),gap_rate=out["gap_hits"]/max(1,out["reasonable"]),
                   three_dimensional_pair_mean=out["distance_sum"]/max(1,out["distance_n"]))
        return out
    pooled={arm:totals(arm) for arm in ARMS}
    seeds={s:{arm:totals(arm,s) for arm in ARMS} for s in (0,1)}
    a,base,edit=(pooled[k] for k in ("a3","a0","a2"))
    gates=dict(against_a0=100*a["unique"]>=105*base["unique"],against_a2=100*a["unique"]>=103*edit["unique"],
         throughput=a["throughput"]>=.95*base["throughput"],reasonable=a["reasonable"]>=base["reasonable"],
         quality_by_seed=all(x["a3"]["reasonable"]>=x["a0"]["reasonable"] for x in seeds.values()),
         properties=all(a[k]>=base[k] for k in ("eform_rate","gap_rate")),
         structure_quality=a["joint_unique"]>=base["joint_unique"])
    out=dict(pooled=pooled,runs=runs,seeds=seeds,cross=cross,gates=gates,verdict="GO" if all(gates.values()) else "STOP",
             confidence={b:bootstrap(rows,"a3",b) for b in ("a0","a1","a2","fixed")})
    save(ROOT/"raw/development-evaluation.json",out)
    print(out["verdict"],gates,flush=True)
    for arm,v in pooled.items():
        print(arm,v["reasonable"],v["unique"],v["throughput"],flush=True)


if __name__=="__main__":
    main()
