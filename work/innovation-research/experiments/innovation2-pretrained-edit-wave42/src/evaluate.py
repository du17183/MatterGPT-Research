"""Score the locked paired development, frozen E3 and same-pool intervention."""
from collections import defaultdict,Counter
from concurrent.futures import ProcessPoolExecutor
from csv import DictWriter
from hashlib import sha256
from math import ceil
import sys

from locations import ROOT,EXPS,read,save
from edit_engine import decide_reserved
from periodic import Graph,c2
from evaluate_development import bootstrap,keyed_rows,match_job,pool_stats,reference

ARMS=("a0","a1","a2","a3","a4")


def with_teacher(path,ledger,metrics,arm,start):
    out=pool_stats(path,ledger,metrics,arm if arm in ("a0","a1","a2") else "teacher",start)
    queue=read(path/"queue.json")
    accepted=[q for q in queue if q.get("edited",False)]
    alive,reps=keyed_rows(path.parent,int(path.name[-3:]))
    edited_ids={q["request_id"] for q in accepted}
    moves=metrics.get("teacher_attempts",[])
    reserved=metrics.get("reservation")
    if arm in ("a3","a4"):
        assert len(moves)==2 and metrics["full_proposals"]==4
        assert metrics["teacher_forward_calls"]==sum(x["forward_calls"] for x in moves)<=6
        for row in moves:
            src=ledger["proposals"][row["source"]]
            dst=ledger["proposals"][row["destination"]]
            assert row["destination"]==row["source"]+4 and row["accepted"]==dst["edited"]
            if row["accepted"]:
                old,new=(Graph.parse(x["slices"]) for x in (src,dst))
                assert old.nodes==new.nodes and old.header==new.header
                assert old.quotient()!=new.quotient()
                assert c2(new.slices(),forced_initial=True)
                assert sum(a!=b for a,b in zip(old.edges,new.edges,strict=True))==1
                pos=row["position"]
                assert new.normalized_edge(pos) not in {old.normalized_edge(i) for i in range(len(old.edges))}
            else:
                assert src["slices"]==dst["slices"]
    out.update(teacher_attempts=len(moves),teacher_edits=sum(m["accepted"] for m in moves),
               teacher_forward=metrics.get("teacher_forward_calls",0),
               repeated_prefix_tokens=metrics.get("prefix_recomputed_token_positions",0),
               reused_prefix_tokens=metrics.get("prefix_reused_token_positions",0),
               teacher_seconds=metrics.get("teacher_seconds",0.),
               native_publish_seconds=metrics.get("teacher_native_and_publish_s",0.),
               reserved=int(reserved is not None),generated_editor_tokens=sum(len(m.get("choices",[])) for m in moves),
               edited_slots=len(edited_ids),edited_reasonable=sum(x["id"] in edited_ids for x in alive),
               edited_unique_representatives=sum(x["id"] in edited_ids for x in reps))
    return out


def compare_pools(result):
    def stable(ledger):
        return [{k:v for k,v in row.items() if k!="kept_slot"} for row in ledger["proposals"]]
    for old,w41,a3,a4,meta3,meta4 in zip(result["a0"],result["a2"],result["a3"],result["a4"],
                                          result["a3_stats"],result["a4_stats"],strict=True):
        assert stable(a3)==stable(a4)
        assert meta3["teacher_attempts"]==meta4["teacher_attempts"]
        baseline=reference.compact_trace(old["proposals"][:4])
        assert reference.compact_trace(w41["proposals"][:4])==baseline
        assert reference.compact_trace(a3["proposals"][:4])==baseline
        selected,event=decide_reserved(a3["proposals"],a3["selected"])
        assert selected==a4["selected"] and event==meta4["reservation"]
        if event:
            inserted=event["inserted"]
            proposals=a4["proposals"]
            candidate=Graph.parse(proposals[inserted]["slices"]).quotient()
            assert all(Graph.parse(r["slices"]).quotient()!=candidate for i,r in enumerate(proposals)
                       if i!=inserted and r["native_parse"])
        assert meta3["reservation"] is None


def main():
    tag=sys.argv[1] if len(sys.argv)>1 else "live"
    locks=read(ROOT/"config/live-seal.json")["rosters"]
    frozen=read(EXPS/"innovation2-q08/raw/probability.json")["checkpoints"]
    rows=[]
    runs=[]
    jobs=[]
    for group,block in locks.items():
        roster_path=ROOT/"config"/f"roster-{group}.json"
        assert sha256(roster_path.read_bytes()).hexdigest()==block["sha256"]
        roster=read(roster_path)
        for ix,seed in enumerate(block["seeds"]):
            roots={arm:ROOT/"raw"/f"{tag}-{group}-s{seed}-{arm}" for arm in ARMS}
            all_ledgers={}
            for arm,run in roots.items():
                counts,generated,metrics=reference.arm_scores(run)
                assert read(generated/"results.json")["weights"]==frozen[str(block["checkpoint"])]
                start=read(run/"runtime.json")["start"]
                ledgers=[]
                for i,metric in enumerate(metrics):
                    ledger=read(generated/"proposal-ledger"/f"{i:03d}.json")
                    assert metric["target"]==roster[i]["structure_group"]
                    ledgers.append(ledger)
                    observed=with_teacher(run/f"pool_{i:03d}",ledger,metric,arm,start)
                    rows.append(dict(group=group,seed=seed,seed_index=ix,arm=arm,pool=i,**observed))
                exact=max(r["last_d4_s"] for r in rows[-8:] if r["last_d4_s"] is not None)
                assert 0<=exact-counts["seconds"]<.1
                assert sum(r["unique"] for r in rows[-8:])==counts["unique"]
                runs.append(dict(group=group,seed=seed,seed_index=ix,arm=arm,reasonable=counts["valid"],
                                 unique=counts["unique"],seconds=exact,rate=60*counts["unique"]/exact))
                all_ledgers[arm]=ledgers
                all_ledgers[f"{arm}_stats"]=metrics
            compare_pools(all_ledgers)
            for i in range(8):
                for challenger in ("a3","a4"):
                    for baseline in ("a0","a1","a2","a3") if challenger=="a4" else ("a0","a1","a2"):
                        jobs.append((group,seed,i,baseline,challenger,roots[baseline],roots[challenger]))
    assert len(rows)==240 and len(runs)==30 and sum(r["b3"] for r in rows)==720
    with (ROOT/"reports/W42E_Per_Composition.csv").open("w",newline="") as f:
        writer=DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with ProcessPoolExecutor(max_workers=4) as pool:
        cross=list(pool.map(match_job,jobs,chunksize=8))
    tracked=defaultdict(Counter)
    for report in cross:
        counter=tracked[f"{report['arm']}-{report['base']}"]
        counter.update(new=list(report["novel"].values()).count("NEW"),
                       lost=list(report["lost"].values()).count("NEW"),
                       unknown=list(report["lost"].values()).count("UNKNOWN")+list(report["novel"].values()).count("UNKNOWN"),
                       new_from_edited_slots=len(report["novel_edited"]))
    save(ROOT/"raw/frozen-e3-cross-arm.json",dict(summary=tracked,per_pool=cross))

    def aggregate(arm,seed_index=None):
        items=[r for r in rows if r["arm"]==arm and (seed_index is None or r["seed_index"]==seed_index)]
        totals={k:sum(q[k] for q in items) for k in items[0] if k not in
                ("target","arm","group","seed","seed_index","pool","last_d4_s")}
        seconds=sum(r["seconds"] for r in runs if r["arm"]==arm and (seed_index is None or r["seed_index"]==seed_index))
        totals.update(seconds=seconds,throughput=60*totals["unique"]/seconds,
                      eform=totals["eform_hits"]/max(1,totals["reasonable"]),
                      gap=totals["gap_hits"]/max(1,totals["reasonable"]),
                      reused_fraction=totals["reused_prefix_tokens"]/max(1,totals["reused_prefix_tokens"]+totals["repeated_prefix_tokens"]))
        return totals

    pooled={arm:aggregate(arm) for arm in ARMS}
    seeds={s:{arm:aggregate(arm,s) for arm in ARMS} for s in range(2)}
    base=pooled["a0"]
    per_arm={}
    for method in ("a3","a4"):
        r=pooled[method]
        gates=dict(delivery=100*r["unique"]>=105*base["unique"],
                   throughput=r["throughput"]>=.95*base["throughput"],
                   reasonable=r["reasonable"]>=base["reasonable"],
                   paired_seed_noninferiority=all(s[method]["reasonable"]>=s["a0"]["reasonable"] for s in seeds.values()),
                   attributes=all(r[k]>=base[k] for k in ("eform","gap")),
                   joint_unique=r["joint_unique"]>=base["joint_unique"])
        per_arm[method]=dict(gates=gates,status="GO" if all(gates.values()) else "STOP")
    output=dict(pooled=pooled,runs=runs,seeds=seeds,cross=tracked,
                intervals={name:bootstrap(rows,*name.split("-")) for name in tracked},
                gates=per_arm,verdict="GO" if any(v["status"]=="GO" for v in per_arm.values()) else "STOP",
                minimum_deliveries=ceil(base["unique"]*1.05),min_throughput=.95*base["throughput"],
                same_teacher_pool_pairs=48,reservation_hurt=pooled["a4"]["unique"]<pooled["a3"]["unique"])
    save(ROOT/"raw/development-evaluation.json",output)
    print(output["verdict"],per_arm)
    print({k:(v["reasonable"],v["unique"],v["throughput"],v["edited_slots"]) for k,v in pooled.items()})


if __name__=="__main__":
    main()
