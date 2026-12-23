"""Audit the staged and live pipeline without excluding any candidate."""
from argparse import ArgumentParser
import hashlib
import json
from pathlib import Path


def read(p):
    return json.loads(p.read_bytes())


def predictions(path):
    pairs=[]
    for line in path.read_text().splitlines():
        if line.strip():
            r=json.loads(line)
            r.pop("wall_s",None)
            pairs.append(r)
    return pairs


def generation_identity(row):
    return tuple(row.get(k) for k in ("request_id","status","native_parse","slices","sampling_seed","reconstruction_seed","tape_sha"))


def geometry(folder,n):
    vals=[]
    for i in range(n):
        sub=folder/f"draw-{i:03d}"
        path=sub/"receipt.json"
        run=read(folder/f"draw-{i:03d}.runtime.json")
        if not path.is_file():
            vals.append(dict(outcome=run["outcome"],status=None,returncode=run["returncode"]))
            continue
        x=read(path)
        r=x["result"]
        out=dict(outcome=run["outcome"],status=r["status"],input=x["input_sha256"],cif=r["cif_sha256"],
            stage2=[st["final_parameters_sha256"] for st in x["stages"]],
            parser=r.get("graph_cert_sha256"),converged=r["diagnostics"].get("relax_converged"))
        if r.get("cif"):
            f=Path(r["cif"])
            if not f.is_file():
                f=sub/"p96/structures"/f.name
            assert hashlib.sha256(f.read_bytes()).hexdigest()==r["cif_sha256"]
        vals.append(out)
    return vals


def digest(path):
    run=read(path/"runtime.json")
    out={}
    summary=[]
    for folder in sorted(path.glob("pool_*")):
        rows=read(folder/"queue.json")
        ev=read(folder/"evaluation_runtime.json")
        # Keep failed pools visible in throughput and equality checks.
        final=folder/"pipeline_result.json"
        data=read(final)["pools"] if final.is_file() else []
        proxy={}
        for name in ("p0","alignn"):
            f=folder/"evaluation/work"/name/"predictions.jsonl"
            proxy[name]=predictions(f) if f.is_file() else None
        out[folder.name]=dict(new_requests=[generation_identity(x) for x in rows],
            geometry=geometry(folder,len(rows)),proxy=proxy,d4=[{k:v for k,v in x.items() if k!="delivered"} for x in data])
        summary.append(dict(pool=folder.name,requests=len(rows),end_state=ev["status"],
            reasonable=sum(x["reasonable_cifs"] for x in data),unique=sum(x["unique_reasonable"] for x in data),
            last_p96=max(read(r)["end"] for r in folder.glob("draw-*.runtime.json"))-run["start"],
            property_first=min((ev[j].get("first_proxy_started",ev[j]["start"]) for j in ("p0","alignn") if j in ev),default=run["end"])-run["start"],
            d4_finished=ev["end"]-run["start"]))
    span=run['end']-run['start']
    unique=sum(p["unique"] for p in summary)
    return dict(total_s=span,reasonable_unique=unique,cifs_min=unique*60/span,
                full=all(x["end_state"]=="DELIVERED" for x in summary),pools=summary),out


def compare(left,right):
    fields=("new_requests","geometry","proxy","d4")
    if left.keys()!=right.keys():
        return dict(pool_mismatch=True)
    result={k:all(left[p][k]==right[p][k] for p in left) for k in fields}
    result["geometry_request_matches"]=sum(a==b for p in left for a,b in zip(left[p]["geometry"],right[p]["geometry"],strict=True))
    result["total_requests"]=sum(len(r["geometry"]) for r in left.values())
    return result


def main():
    ap=ArgumentParser()
    ap.add_argument("experiment",type=Path)
    a=ap.parse_args()
    raw=a.experiment/"raw"
    eligible=[d for d in raw.iterdir() if (d/"runtime.json").is_file() and
              d.name.startswith(("051-replay-","052-","101-live-","102-live-"))]
    data={d.name:digest(d) for d in sorted(eligible)}
    comparisons={}
    pairs=[("051-replay-cold","051-replay-warm"),
           ("051-replay-warm","052-replay-proxy-pool"),
           ("052-replay-proxy-pool","052-replay-proxy-stream")]
    pairs+=[(f"052-live-{i}-{p}",f"052-live-{i}-{q}") for i in range(1,4)
            for p,q in (("warm","proxy-pool"),("proxy-pool","proxy-stream"))]
    pairs+=[(f"101-live-{i}-stream-d4-cold",f"101-live-{i}-stream-d4-warm") for i in range(1,4)]
    pairs+=[(f"102-live-{i}-pool-d4-warm",f"102-live-{i}-stream-d4-warm") for i in (1,2)]
    for p,q in pairs:
        if p not in data or q not in data:
            continue
        left,a_=data[p]
        right,b_=data[q]
        cmp=compare(a_,b_)
        marker=all(cmp.get(k,False) for k in ("new_requests","geometry","proxy","d4"))
        comparisons[f"{p}__{q}"]=dict(**cmp,quality_equal=marker,baseline_cifs_min=left["cifs_min"],
            candidate_cifs_min=right["cifs_min"],throughput_ratio=right["cifs_min"]/left["cifs_min"] if left["cifs_min"] else None)
    gates={}
    for wave,control,treatment in (("052","proxy-pool","proxy-stream"),("101","stream-d4-cold","stream-d4-warm")):
        pmt=[comparisons.get(f"{wave}-live-{i}-{control}__{wave}-live-{i}-{treatment}") for i in range(1,4)]
        ready=[z for z in pmt if z is not None]
        gate=len(ready)==3 and all(z["quality_equal"] and (z["throughput_ratio"] or 0.)>=1.10 for z in ready)
        gates[wave]=dict(blocks_measured=len(ready),blocks_required=3,threshold=1.10,passed=gate,
                         ratios=[r["throughput_ratio"] for r in ready])
    report=dict(runs={k:v[0] for k,v in data.items()},comparisons=comparisons,primary_gates=gates)
    root=a.experiment/"reports"
    root.mkdir(exist_ok=True)
    (root/"pipeline_audit.json").write_text(json.dumps(report,indent=2)+"\n")
    for key,val in comparisons.items():
        print(key,round(val["throughput_ratio"] or 0.,4),val["quality_equal"],
              val.get("geometry_request_matches"),val.get("total_requests"))
    print(report["primary_gates"])


if __name__=="__main__":
    main()
