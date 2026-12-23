"""Verify token and downstream parity, then calculate paired online throughput."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import mean, median
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"innovation2-wave2/src"))
from audit_pipeline import compare, digest


def operator(path):
    def read(mode):
        return {f.name:json.loads(f.read_bytes()) for f in (path/mode).glob("pool_*.json")}
    a=read("host")
    assert a
    fields=("status","tape_sha","slices","native_parse")
    result={}
    for d in sorted(path.glob("*/")):
        b=read(d.name)
        if not b:
            continue
        assert a.keys()==b.keys()
        stats=[e["metrics"] for e in b.values()]
        pairs=[(ra,rb) for k in a for ra,rb in zip(a[k]["requests"],b[k]["requests"],strict=True)]
        mismatch=[x["request_id"] for x,y in pairs if any(x[k]!=y[k] for k in fields)]
        speedups=[a[k]["metrics"]["wall_s"]/b[k]["metrics"]["wall_s"] for k in a]
        old=sum(x["metrics"]["wall_s"] for x in a.values())
        new=sum(x["wall_s"] for x in stats)
        cold=sum(x.get("capture_s",0) for x in stats)
        result[d.name]=dict(requests=len(pairs),diffs=mismatch,total_model_loop_s=new,
                            capture_setup_s=cold, speedup=old/new,
                            speedup_including_capture=old/(new+cold),
                            median_ratio=median(speedups),min_ratio=min(speedups))
    return result


def workload(path, block):
    result={}
    for mode in ("host","bucket8"):
        out=path/f"236-live-{block}-{mode}"
        gen=path/f"236-live-{block}-{mode}-generate"
        summary, evidence=digest(out)
        profile=json.loads((gen/"results.json").read_bytes())
        phases=[x["wall_s"] for x in profile["measurements"]]
        summary["generation_s"]=sum(phases)
        summary["capture_s"]=sum(x.get("capture_s",0) for x in profile["measurements"])
        summary["pools_per_arm"]=len(phases)
        result[mode]=(summary,evidence)
    a,base=result["host"]
    b,new=result["bucket8"]
    check=compare(base,new)
    requested=("new_requests","geometry","proxy","d4")
    delta=100*(b["cifs_min"]/a["cifs_min"]-1) if a["cifs_min"] else 0
    return dict(host=a,bucket8=b,parity=check,gain_pp=delta,
                passed=a["full"] and b["full"] and all(check[k] for k in requested) and delta>=10)


def main():
    p=ArgumentParser()
    p.add_argument("experiment",type=Path)
    a=p.parse_args()
    raw=a.experiment/"raw"
    dirs=["236-exact-device-dev","236-device-held-b3","236-device-held-b12"]
    results={d:operator(raw/d) for d in dirs}
    (raw/"236-stage-comparison.json").write_text(json.dumps(results,indent=2)+"\n")
    online={}
    for i in range(2):
        if all((raw/f"236-live-{i}-{k}"/"runtime.json").is_file() for k in ("host","bucket8")):
            online[str(i)]=workload(raw,i)
    if online:
        gains=[x["gain_pp"] for x in online.values()]
        accept=len(online)==2 and all(x["passed"] for x in online.values())
        d=dict(blocks=online,mean_relative_gain_pct=mean(gains),passed=accept)
        (raw/"236-online-comparison.json").write_text(json.dumps(d,indent=2)+"\n")


if __name__=="__main__":
    main()
