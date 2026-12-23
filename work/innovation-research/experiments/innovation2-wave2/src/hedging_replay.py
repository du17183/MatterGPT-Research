"""Fixed-concurrency hedging on paired actual P96 service duration observations."""
import csv
import json
from pathlib import Path
import statistics
import sys


def read(p):
    return json.loads(p.read_bytes())


def case(root):
    origin=read(root/"runtime.json")["start"]
    result={}
    for pool in root.glob("pool_*"):
        begin=read(pool/"generation_runtime.json")["end"]-origin
        for i,row in enumerate(read(pool/"queue.json")):
            stage=read(pool/f"draw-{i:03d}.runtime.json")
            path=pool/f"draw-{i:03d}"/"receipt.json"
            geo=read(path)["result"] if path.exists() else {}
            result[row["request_id"]]=dict(release=begin,start=stage["start"]-origin,
                 elapsed=stage["end"]-stage["start"],status=stage["outcome"],hash=geo.get("cif_sha256"))
    return result


def run(primaries,repeats,w_limit,threshold):
    waiting=sorted(primaries,key=lambda k:(primaries[k]["release"],primaries[k]["start"],k))
    active=[]
    pending=[]
    done={}
    retried=set()
    cost=0.
    races_won=0
    now=0.
    while len(done)<len(primaries):
        ends=sorted([a for a in active if a["end"]<=now],key=lambda a:(a["end"],a["raced"]))
        for finish in ends:
            ident=finish["id"]
            if ident in done:
                continue
            now_done=finish["end"]
            races_won+=int(finish["raced"])
            done[ident]=now_done
            for replica in [a for a in active if a["id"]==ident]:
                cost+=min(now_done,replica["end"])-replica["start"]
            active=[a for a in active if a["id"]!=ident]
        while waiting and primaries[waiting[0]]["release"]<=now:
            pending.append(waiting.pop(0))
        while len(active)<w_limit and pending:
            task=pending.pop(0)
            active.append(dict(id=task,start=now,end=now+primaries[task]["elapsed"],raced=False))
        if threshold is not None and not pending:
            available=w_limit-len(active)
            eligible=sorted((i["start"],i["id"]) for i in active if not i["raced"] and
                            i["id"] not in retried and now-i["start"]>=threshold-1e-10)
            for _,task in eligible[:available]:
                active.append(dict(id=task,start=now,end=now+repeats[task]["elapsed"],raced=True))
                retried.add(task)
        times=[a["end"] for a in active]
        if waiting:
            times.append(primaries[waiting[0]]["release"])
        if threshold is not None and not pending and len(active)<w_limit:
            times += [a["start"]+threshold for a in active if not a["raced"] and
                      a["id"] not in retried and a["start"]+threshold>now+1e-10]
        if times:
            now=min(times)
    latencies=sorted(done[k]-primaries[k]["release"] for k in done)
    return dict(wall=max(done.values()),p95=statistics.quantiles(latencies,n=100,method="inclusive")[94],
                cpu_slot_s=cost,hedges=len(retried),hedges_win=races_won,logical=len(done))


def main():
    root=Path(sys.argv[1])
    results=[]
    for b in (1,2):
        folder=root/"raw"
        a=case(folder/f"102-live-{b}-pool-d4-warm")
        r=case(folder/f"102-live-{b}-stream-d4-warm")
        assert a.keys()==r.keys()
        assert all(a[k]["status"]==r[k]["status"] and a[k]["hash"]==r[k]["hash"] for k in a)
        training=case(folder/f"102-live-{3-b}-pool-d4-warm")
        rank=statistics.quantiles([x["elapsed"] for x in training.values()],n=20,method="inclusive")[16]
        for policy,quantile in (("no_hedge",None),("p85_when_idle",rank)):
            results.append(dict(block=b,policy=policy,trigger_s=quantile,**run(a,r,4,quantile)))
    target=root/"raw/059-hedging"
    target.mkdir(exist_ok=True)
    with (target/"059_paired_hedge_replay.csv").open("w") as f:
        w=csv.DictWriter(f,fieldnames=list(results[0]),lineterminator="\n")
        w.writeheader();w.writerows(results)
    (target/"scope.json").write_text(json.dumps(dict(scope="measured paired P96 service times from two entire live arms, replay only",
        resources="four slots, hedge only when no original is queued, charge time until cancellation",
        no_shared_state="no duplicate was actually scheduled, cancelled or timed in this diagnostic",
        boundary="P96 completion, not D4 or whole-flow throughput; ignores cancellation and contention overhead"),
        indent=2)+"\n")


if __name__=="__main__":
    main()
