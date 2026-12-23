"""Compare dispatch policies on complete fixed-resource delivery receipts."""
from argparse import ArgumentParser
import json
from pathlib import Path

from audit_first_delivery import delivery
from audit_staged import compare,digest,path_trace,read

METHODS={
    "357":("critical",("fifo","length")),
    "358":("proxy-eager",("lazy","fenced")),
    "359":("shared",("lazy","fenced")),
    "360":("paced",("fenced","shared")),
    "361":("compacted",("bucket8","grouped")),
}


def main():
    p=ArgumentParser()
    p.add_argument("experiment",type=Path)
    p.add_argument("method",choices=METHODS)
    args=p.parse_args()
    raw=args.experiment/"raw"
    design=read(args.experiment/"config"/f"{args.method}-protocol.json")
    treatment,controls=METHODS[args.method]
    blocks={}
    for b in ("a","b"):
        names={arm:raw/f"{args.method}-live-{b}-{arm}" for arm in (*controls,treatment)}
        if any(not (v/"startup_schedule.json").exists() for v in names.values()):
            continue
        arms,evidence={},{}
        for arm,folder in names.items():
            summary,evidence[arm]=digest(folder)
            trace=path_trace(folder)
            timing=delivery(folder,read(folder/"runtime.json"))
            arms[arm]=dict(**summary,**timing,max_p96_end_s=max(x["last_p96_s"] for x in trace["pools"]),
                first_generation_publication_s=min(x["publish_s"] for x in trace["pools"]))
            if args.method=="361":
                generated=read(folder.with_name(folder.name+"-generate")/"results.json")
                arms[arm].update(device_engine_wall_s=generated["ended"]-generated["started"],
                    max_allocated_bytes=generated["max_allocated_bytes"],
                    migrations=max(x.get("migrations",0) for x in generated["measurements"]))
        left=evidence[controls[0]]
        parity={arm:compare(left,out) for arm,out in evidence.items()}
        same=all(row.get(k,False) for row in parity.values() for k in ("new_requests","geometry","proxy","d4"))
        full=all(x["full"] and len(x["pools"])==8 and all(y["requests"]==design["requests_per_pool"] for y in x["pools"])
                 for x in arms.values())
        specific={}
        if args.method in ("359","360"):
            folder=names[treatment]
            ready=folder/"resident_workers/shared/ready.json"
            receipt=read(ready) if ready.is_file() else {}
            pids=set(receipt.get("workers",{}).values())
            submitted=[read(f) for f in folder.glob("pool_*/draw-*.runtime.json")]
            accepted=[row for row in submitted if row["outcome"]!="GENERATION_FILTER"]
            shared_only=bool(accepted and len(pids)==6 and receipt.get("threads")==1 and
                             all(row.get("worker_pid") in pids for row in accepted))
            specific=dict(shared_only=shared_only,geometry_jobs=len(accepted),prepare_receipt=receipt)
            full=full and shared_only
        changes={k:100*(arms[treatment]["cifs_min"]/arms[k]["cifs_min"]-1)
                 if arms[k]["cifs_min"] else None for k in controls}
        blocks[b]=dict(arms=arms,parity=parity,fully_delivered=full,throughput_pct=changes,**specific,passes=bool(
            same and full and all(v is not None and v>=10 for v in changes.values())))
    data=dict(method=args.method,candidate=treatment,baselines=controls,blocks=blocks,
              passes=len(blocks)==2 and all(x["passes"] for x in blocks.values()))
    (raw/f"{args.method}-audit.json").write_text(json.dumps(data,indent=2)+"\n")


if __name__=="__main__":
    main()
