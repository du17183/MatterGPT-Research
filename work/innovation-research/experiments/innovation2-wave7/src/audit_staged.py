"""Verify the four-arm critical-path experiment from immutable per-pool receipts."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import mean
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"innovation2-wave2/src"))
from audit_pipeline import digest, compare

ARMS=("lazy-host","lazy-bucket8","staged-host","staged-bucket8")


def read(path):
    return json.loads(path.read_bytes())


def path_trace(run):
    clock=read(run/"runtime.json")
    t=clock["start"]
    pools=[]
    for pool in sorted(run.glob("pool_*/")):
        files=list(pool.glob("draw-*.runtime.json"))
        assert files
        stages=[read(f) for f in files]
        prop=read(pool/"evaluation_runtime.json")
        runtime=read(pool/"generation_runtime.json")
        record=dict(pool=pool.name,publish_s=min(x["enqueue"] for x in stages)-t,
          first_p96_s=min(x["start"] for x in stages)-t,last_p96_s=max(x["end"] for x in stages)-t,
          generate_s=runtime["wall_s"],d4_ready_s=prop.get("d4",{}).get("start",prop["end"])-t,
          delivered_s=prop["end"]-t)
        for p in ("p0","alignn"):
            if p in prop:
                record[p+"_first_s"]=prop[p].get("first_proxy_started",prop[p]["start"])-t
                record[p+"_ready_s"]=prop[p].get("last_proxy_finished",prop[p]["end"])-t
        pools.append(record)
    warm=[]
    for i in run.glob("**/warm.json"):
        m=read(i)
        warm.append(dict(role=m["role"],start_s=m["start"]-t,ready_s=m["end"]-t,peak_kib=m["peak_kib"]))
    launch=[]
    for i in run.glob("*-resident/worker-*/launch.json"):
        g=read(i)
        launch.append(dict(kind=i.parents[1].name,core=g["core"],launch_s=g["time"]-t))
    return dict(total_s=clock["end"]-t, pools=pools,warm_receipts=warm,proxy_launches=launch)


def improvement(new,old):
    if old["cifs_min"]<=0:
        return None
    return 100*(new["cifs_min"]/old["cifs_min"]-1)


def main():
    p=ArgumentParser()
    p.add_argument("experiment",type=Path)
    a=p.parse_args()
    raw=a.experiment/"raw"
    cohorts={}
    matched=("new_requests","geometry","proxy","d4")
    for b in ("a","b"):
        files={arm:raw/f"336-live-{b}-{arm}" for arm in ARMS}
        if any(not (x/"runtime.json").is_file() for x in files.values()):
            continue
        summary={}
        evidence={}
        for arm,folder in files.items():
            summary[arm],evidence[arm]=digest(folder)
        parity={arm:compare(evidence["lazy-host"],evidence[arm]) for arm in ARMS}
        same=all(hit.get(k,False) for hit in parity.values() for k in matched)
        complete=all(run["full"] and len(run["pools"])==8 and
                     all(row["requests"]==3 for row in run["pools"]) for run in summary.values())
        schedules={arm:read(folder/"startup_schedule.json") for arm,folder in files.items()}
        healthy=not any(row["errors"] for row in schedules.values())
        eligible=same and complete and healthy
        package=improvement(summary["staged-bucket8"],summary["lazy-host"])
        incremental=improvement(summary["staged-bucket8"],summary["staged-host"])
        stage=improvement(summary["staged-host"],summary["lazy-host"])
        old=improvement(summary["lazy-bucket8"],summary["lazy-host"])
        cohorts[b]=dict(arms=summary,parity=parity,package_gain_pct=package,
          device_increment_pct=incremental,staging_only_pct=stage,device_lazy_pct=old,
          complete=complete,startup_healthy=healthy,
          trace={arm:path_trace(folder) for arm,folder in files.items()},
          package_pass=bool(eligible and package is not None and package>=10),
          device_increment_pass=bool(eligible and incremental is not None and incremental>=10))
    if cohorts:
        (raw/"336-online-audit.json").write_text(json.dumps(dict(blocks=cohorts,blocks_complete=len(cohorts),
          package_pass=(len(cohorts)==2 and all(z["package_pass"] for z in cohorts.values())),
          device_increment_pass=(len(cohorts)==2 and all(z["device_increment_pass"] for z in cohorts.values())),
          mean_package_gain_pct=mean(z["package_gain_pct"] for z in cohorts.values() if z["package_gain_pct"] is not None)),
          indent=2)+"\n")


if __name__=="__main__":
    main()
