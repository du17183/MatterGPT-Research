"""Receipt-order, exact-content reuse and deadline analyses of actual online runs."""
import csv
import hashlib
import json
from pathlib import Path
import statistics
import sys


def read(p):
    return json.loads(p.read_bytes())


def rows(p):
    return [json.loads(line) for line in p.read_text().splitlines() if line]


def write(path,data):
    fields=list(dict.fromkeys(k for row in data for k in row))
    with path.open("w") as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator="\n")
        w.writeheader()
        w.writerows(data)


def match(expected,answers):
    by={}
    for answer in answers:
        key=(answer["structure_sha256"],answer["cif_sha256"])
        if key in by and by[key]!=answer:
            raise ValueError("same SHA pair produced inconsistent proxy properties")
        by[key]=answer
    keys={(x["structure_sha256"],x["cif_sha256"]) for x in expected}
    if keys!=set(by):
        raise ValueError("missing or extra proxy receipt")
    return [by[x["structure_sha256"],x["cif_sha256"]] for x in expected]


def main():
    root=Path(sys.argv[1])
    a=root/"raw/054-061-062-099-receipts"
    a.mkdir(exist_ok=True)
    raw=root/"raw"
    order=[]
    cache=[]
    timings=[]
    windows=[]
    for arm in ("051-replay-cold","051-replay-warm","052-replay-proxy-pool","052-replay-proxy-stream",
                "052-live-1-proxy-pool","052-live-1-proxy-stream"):
        d=raw/arm
        run=read(d/"runtime.json")
        completions=[]
        seen={"p0":set(),"alignn":set()}
        for folder in sorted(d.glob("pool*")):
            work=folder/"evaluation/work"
            expected=[row["geometry"] for row in read(work/"endpoint_records.json") if row["geometry"]["valid"]]
            for gate in ("p0","alignn"):
                actual=[{k:v for k,v in ans.items() if k!="wall_s"} for ans in rows(work/gate/"predictions.jsonl")]
                pass_forward=match(expected,actual)
                assert match(expected,actual[::-1])==pass_forward
                erroneous=actual[:]
                erroneous[0]=dict(erroneous[0],cif_sha256="0"*64)
                rejected=False
                try:
                    match(expected,erroneous)
                except ValueError:
                    rejected=True
                assert rejected
                order.append(dict(arm=arm,pool=folder.name,proxy=gate,logical_outputs=len(expected),
                                  reordered_join_exact=True,damaged_identity_rejected=True))
                for response in actual:
                    fingerprint=hashlib.sha256(json.dumps(response.get("identity",response.get("weight_sha")),
                                              sort_keys=True).encode()).hexdigest()
                    k=(fingerprint,response["structure_sha256"],response["cif_sha256"])
                    hit=k in seen[gate]
                    cache.append(dict(arm=arm,pool=folder.name,proxy=gate,model_and_input_key="/".join(k),
                                       natural_reuse=hit))
                    seen[gate].add(k)
            for f in folder.glob("draw-*.runtime.json"):
                runtime=read(f)
                job=f.parent/f.name.removesuffix(".runtime.json")/"receipt.json"
                if job.is_file():
                    internal=read(job)["full_wall_s"]
                    timings.append(dict(arm=arm,pool=folder.name,launch_and_return_wall_s=runtime["end"]-runtime["start"],
                        p96_internal_wall_s=internal,
                        wrapper_minus_internal_s=runtime["end"]-runtime["start"]-internal,case=read(job)["case"]))
            data=read(folder/"pipeline_result.json")["pools"][0]
            completions.append((data["delivered"]-run["start"],data["unique_reasonable"],data["selected_unique"]))
        for t in (20,30,40,60):
            windows.append(dict(arm=arm,deadline_s=t,delivered_pools=sum(s<=t for s,_,_ in completions),
                 delivered_reasonable_unique=sum(n for s,n,_ in completions if s<=t),
                 delivered_selected=sum(n for s,_,n in completions if s<=t),
                 total_pools=len(completions)))
    write(a/"054_join_identity.csv",order)
    write(a/"061_cache_hit_audit.csv",cache)
    write(a/"062_stage_wall.csv",timings)
    write(a/"099_deadline_replay.csv",windows)
    (a/"scope.json").write_text(json.dumps(dict(affected_records=len(order),cache_lookups=len(cache),
        cache_hits=sum(r["natural_reuse"] for r in cache),wall_medians={arm:statistics.median(r["wrapper_minus_internal_s"]
            for r in timings if r["arm"]==arm) for arm in sorted({r["arm"] for r in timings})},
        limitations="Receipt reordering and damaged test copies exercise join validation. Cache and cutoff rows are audits/replays, no actual early cut or cache-acceleration claim."),
        indent=2)+"\n")


if __name__=="__main__":
    main()
