"""Audit fully counted cold-start to D4 experiments using the existing parity receipts."""
from argparse import ArgumentParser
from collections import Counter
import json
import os
from pathlib import Path
from statistics import geometric_mean
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"innovation2-wave2/src"))
from audit_pipeline import compare,digest,read

KEYS=("new_requests","geometry","proxy","d4")
TERMINAL={"DELIVERED","NO_RECONSTRUCTED_CIF"}
OPTIMIZER_KEYS=("trace_sha","grad_trace_sha","point_trace_sha","objectives_sha",
                "final_parameters_sha256","physical_scalar_evaluations","optimizer_nfev","optimizer_njev")


def optimizer(run):
    result={}
    for receipt in sorted(run.glob("pool_*/draw-*/receipt.json")):
        stage=read(receipt)["stages"]
        result[str(receipt.relative_to(run))]=[
            {key:value[key] for key in OPTIMIZER_KEYS if key in value} for value in stage]
    return result


def progress(run):
    clock=read(run/"runtime.json")
    t=clock["start"]
    pools=sorted(run.glob("pool_*"))
    per_draw=[read(f) for d in pools for f in d.glob("draw-*.runtime.json")]
    per_pool=[read(d/"evaluation_runtime.json") for d in pools]
    generation=read(run/"generation_process.json")
    gsummary=read(run.with_name(run.name+"-generate")/"results.json")
    target_time={d.name:p["end"]-t for d,p in zip(pools,per_pool,strict=True)}
    trace_file=run/"adaptive_trace.json"
    trace=read(trace_file) if trace_file.is_file() else []
    assigned=[x for x in trace if x["action"]=="dispatch"]
    pids=set(d["worker_pid"] for d in per_draw if "worker_pid" in d)
    reqs=[row for d in pools for row in read(d/"queue.json")]
    ids=[row["request_id"] for row in reqs]
    assert len(ids)==len(set(ids)) and len(ids)==len(per_draw)
    assert all(d["request"] in ids for d in per_draw)
    if trace:
        assert {x["request"] for x in assigned}==set(ids)
        assert len(assigned)==len(ids)
    route_by_id={x["request"]:x["route"] for x in assigned}
    broker_ready=run/"resident_workers/shared/ready.json"
    pool_pids=set(read(broker_ready)["workers"].values()) if broker_ready.is_file() else set()
    actual_routes=Counter()
    for row in per_draw:
        if "worker_pid" not in row or not trace:
            continue
        actual="shared" if row["worker_pid"] in pool_pids else "private"
        actual_routes[actual]+=1
        actual_routes["differs_from_dispatch"]+=int(actual!=route_by_id[row["request"]])
    assert generation["returncode"]==0 and "4090" in gsummary["device"]
    raw=list(run.glob("**/ready.json"))
    readiness=[dict(name=str(f.relative_to(run)),ready=read(f)["ready"]-t) for f in raw]
    gen_dir=run.with_name(run.name+"-generate")
    for key in ("model_ready.json","validator_ready.json"):
        path=gen_dir/key
        if path.is_file():
            readiness.append(dict(name=key,ready=read(path)["ready"]-t))
    return dict(logical_requests=len(ids),first_publication_s=min(r["enqueue"] for r in per_draw)-t,
        generate_exit_s=generation["end"]-t,p96_finish_s=max(r["end"] for r in per_draw)-t,
        first_d4_s=min((p["end"]-t for p in per_pool if p["status"]=="DELIVERED"),default=None),
        delivery_by_pool_s=target_time,request_statuses=dict(Counter(r["outcome"] for r in per_draw)),
        worker_pids=len(pids),routes=dict(Counter(x["route"] for x in assigned)),
        actual_routes=dict(actual_routes),
        loans=sum(x["lent"] for x in assigned),readiness=readiness,
        weights=gsummary["weights"],span_s=clock["end"]-t)


def compare_block(paths,candidate,n_pools,n_draws,threshold):
    stats,rows,solver={},{},{}
    for arm,location in paths.items():
        stats[arm],rows[arm]=digest(location)
        stats[arm]["timeline"]=progress(location)
        solver[arm]=optimizer(location)
    controls=[arm for arm in paths if arm!=candidate]
    parity={b:compare(rows[b],rows[candidate]) for b in controls}
    for baseline,record in parity.items():
        record["optimizer_trace"]=solver[baseline]==solver[candidate]
        record["frozen_weights"]=stats[baseline]["timeline"]["weights"]==stats[candidate]["timeline"]["weights"]
    keys=(*KEYS,"optimizer_trace","frozen_weights")
    parity_ok=all(all(r.get(k,False) for k in keys) and r.get("total_requests")==n_pools*n_draws
                  for r in parity.values())
    complete=all(len(a["pools"])==n_pools and all(
        p["requests"]==n_draws and p["end_state"] in TERMINAL for p in a["pools"]) for a in stats.values())
    changes={b:100*(stats[candidate]["cifs_min"]/stats[b]["cifs_min"]-1) if
             stats[b]["cifs_min"]>0 else None for b in controls}
    passes=complete and parity_ok and all(v is not None and v>=threshold for v in changes.values())
    return dict(arms=stats,parity=parity,parity_ok=parity_ok,complete=complete,changes_pct=changes,passes=passes)


def main():
    p=ArgumentParser()
    p.add_argument("wave",type=Path)
    p.add_argument("label")
    p.add_argument("--candidate",default="adaptive")
    p.add_argument("--controls",nargs="+",default=("fenced","shared"))
    p.add_argument("--blocks",nargs="+",default=("a","b","c"))
    p.add_argument("--pools",type=int,default=7)
    p.add_argument("--threshold",type=float,default=10.)
    args=p.parse_args()
    raw=args.wave/"raw"
    results={}
    for b in args.blocks:
        paths={arm:raw/f"{args.label}-{b}-{arm}" for arm in (*args.controls,args.candidate)}
        if any(not (d/"startup_schedule.json").is_file() or not (d/"runtime.json").is_file()
               for d in paths.values()):
            continue
        x=compare_block(paths,args.candidate,args.pools,3,args.threshold)
        results[b]=x
        print(b,x["complete"],x["parity_ok"],{k:round(v,2) if v is not None else None for k,v in x["changes_pct"].items()},
             {k:(round(a["total_s"],2),a["reasonable_unique"],a["timeline"]["loans"]) for k,a in x["arms"].items()})
    effect={}
    if results:
        for b in args.controls:
            outcomes=[d["changes_pct"][b] for d in results.values()]
            finite=[x for x in outcomes if x is not None]
            effect[b]=dict(per_block_pct=outcomes,min_pct=min(finite) if finite else None,
                geometric_mean_pct=100*(geometric_mean(1+v/100 for v in finite)-1) if finite and min(finite)>-100 else None)
    output=dict(label=args.label,candidate=args.candidate,blocks=results,threshold_pct=args.threshold,
                effects=effect,passes=(len(results)==len(args.blocks) and all(b["passes"] for b in results.values())))
    final=raw/f"{args.label}-audit.json"
    temp=raw/f".{args.label}-audit-{os.getpid()}.tmp"
    temp.write_text(json.dumps(output,indent=2)+"\n")
    temp.replace(final)


if __name__=="__main__":
    main()
