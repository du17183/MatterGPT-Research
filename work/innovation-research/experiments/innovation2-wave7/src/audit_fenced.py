"""Audit the GPU-ready guard and strong baseline without filtering pools."""
from argparse import ArgumentParser
import json
from pathlib import Path

from audit_staged import compare,digest,path_trace,read

ARMS=("lazy-host","lazy-bucket8","fenced-bucket8")


def main():
    p=ArgumentParser()
    p.add_argument("experiment",type=Path)
    args=p.parse_args()
    raw=args.experiment/"raw"
    results={}
    for block in ("a","b"):
        runs={arm:raw/f"354-live-{block}-{arm}" for arm in ARMS}
        if any(not (run/"startup_schedule.json").is_file() for run in runs.values()):
            continue
        arms,evidence,trace={},{},{}
        for arm,run in runs.items():
            arms[arm],evidence[arm]=digest(run)
            trace[arm]=path_trace(run)
        parity={arm:compare(evidence["lazy-host"],evidence[arm]) for arm in ARMS}
        same=all(x.get(k,False) for x in parity.values() for k in ("new_requests","geometry","proxy","d4"))
        full=all(x["full"] and len(x["pools"])==8 and all(y["requests"]==3 for y in x["pools"])
                  for x in arms.values())
        fence=read(runs["fenced-bucket8"]/"startup_schedule.json")
        pulses=[q for q in fence["starts"] if q["stage"]=="first-pool"]
        first=min(p["publish_s"] for p in trace["fenced-bucket8"]["pools"])
        started=read(runs["fenced-bucket8"]/"runtime.json")["start"]
        earliest_proxy=min(q["launch_s"] for q in trace["fenced-bucket8"]["proxy_launches"])
        guard=len(pulses)==1 and not fence["errors"] and first<=pulses[0]["at"]-started<=earliest_proxy
        q=lambda name:arms[name]["cifs_min"]
        incremental=100*(q("fenced-bucket8")/q("lazy-bucket8")-1)
        package=100*(q("fenced-bucket8")/q("lazy-host")-1)
        results[block]=dict(arms=arms,trace=trace,parity=parity,complete=full,fence_pass=guard,
            incremental_pct=incremental,package_pct=package,
            once=bool(full and same and guard and incremental>=10),
            package_once=bool(full and same and guard and package>=10))
    (raw/"354-audit.json").write_text(json.dumps(dict(blocks=results,
        passes=len(results)==2 and all(x["once"] for x in results.values()),
        package_passes=len(results)==2 and all(x["package_once"] for x in results.values())),indent=2)+"\n")


if __name__=="__main__":
    main()
