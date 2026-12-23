"""Join and seal the profiling roster without executing any backend."""
import csv,json,hashlib
from pathlib import Path
from collections import Counter
from statistics import median

ROOT=Path(__file__).resolve().parents[1]
H=next(ROOT.parent.glob("P95_*"))/"manifests/history_rows.json"
D=next(ROOT.parent.glob("P96_*"))/"data/P96_historical_8100_results.csv"
A=ROOT/"P314_p96_source_and_runtime_audit"

def digest(path):
    return hashlib.file_digest(path.open("rb"),"sha256").hexdigest() if hasattr(hashlib,"file_digest") else hashlib.sha256(path.read_bytes()).hexdigest()

def check(path, parents):
    parent=path.parents[parents]
    expected={v.strip():h for h,v in (line.split("  ",1) for line in (parent/"SHA256SUMS").read_text().splitlines())}
    h=digest(path)
    assert expected[path.relative_to(parent).as_posix()]==h
    return h

def hashstr(x):return hashlib.sha256(x.encode()).hexdigest()
def write(path,rows):
    with path.open("x",newline="") as f:
        writer=csv.DictWriter(f,list(rows[0]));writer.writeheader();writer.writerows(rows)

def select():
    old={r["id"]:r for r in json.loads(H.read_text())}
    data=list(csv.DictReader(D.open()))
    assert set(old)=={r["id"] for r in data} and len(data)==8100
    lock={str(H):check(H,1),str(D):check(D,1)}
    cutoff=median(float(old[r["id"]]["reconstruct_wall"]) for r in data
         if r["status"]=="UNIQUE_CIF" and old[r["id"]]["reconstruct_wall"])
    choices=[]
    for r in data:
        o=old[r["id"]]
        assert r["input_sha256"]==hashstr(o["raw"])
        if not (o.get("normal_readout") and o.get("nodes_exact") and o.get("reconstruction_rng_seed") is not None):
            continue
        graph=r["graph_sha"] or o.get("parser_hash") or r["input_sha256"]
        secs=float(o["reconstruct_wall"] or 0)
        ok=r["status"]=="UNIQUE_CIF" and (o.get("relax_converged") is not False)
        status="fast" if ok and secs<=cutoff else "slow" if ok else "failure"
        n=int(o["nodes_exact"]);m=int(o["edges_exact"] or 0);rnk=o["pooled_voltage_rank"];p=int(o["parallel_edges"] or 0)
        fail="passed" if ok else str(o["failure_attribution"] or r["status"])
        choices.append(dict(request=r["id"],historical_set=r["request"],stratum=status,n=n,m=m,
              adjacent_parallel=p,rank=rnk or 0,components=o["quotient_components"] or 0,
              failure=fail,history_status=r["status"],history_wall=secs,history_cif=r["cif"],
              history_cif_sha=r["cif_sha256"],graph_sha=graph,e2=r["e2_group"] or "",
              seed=int(o["reconstruction_rng_seed"]),index=int(o["index"]),input_sha=r["input_sha256"],raw=o["raw"]))
    seen=set()
    def tokens(r):
        return [min(r["n"]//5,4),min(r["m"]//27,4),min(r["adjacent_parallel"]//7,4),r["rank"],r["components"],
             ("timeout" if "TIMEOUT" in r["failure"].upper() or r["history_status"]=="TIMEOUT" else
              r["failure"]),round(min(r["history_wall"],25)/5),r["request"].split(":")[0]]
    out=[]
    for split,quota in (("discovery",28),("holdout",12)):
        for c in ("fast","slow","failure"):
            used=Counter()
            pool=[r for r in choices if r["stratum"]==c]
            for j in range(quota):
                available=[r for r in pool if not set((r["graph_sha"],r["input_sha"],*(["eq:"+r["e2"]] if r["e2"] else [])))&seen]
                # Keep two naturally occurring long timeouts for discovery if the archive has them.
                if c=="failure" and split=="discovery" and j<2:
                    pat=[r for r in available if r["history_status"]=="TIMEOUT"]
                    if pat: available=pat
                r=min(available,key=lambda z:(sum(used[(i,v)] for i,v in enumerate(tokens(z))),
                    hashstr(f"314337|{split}|{c}|{z['request']}")))
                seen.update((r["graph_sha"],r["input_sha"],*(["eq:"+r["e2"]] if r["e2"] else [])))
                used.update(enumerate(tokens(r)))
                out.append(dict(case_id=f"{split[0]}_{c}_{j:02}",split=split,**r))
    for r in out:
        if r["split"]=="discovery" and r["history_cif"]:
            assert digest(Path(r["history_cif"]))==r["history_cif_sha"]
    batches=[r for r in out if r["split"]=="discovery"]
    write(A/"P314_Sample_Manifest.csv",[{k:v for k,v in r.items() if k!="raw"} for r in batches])
    (ROOT/"manifests/discovery.json").write_text(json.dumps(batches,ensure_ascii=False))
    (ROOT/"manifests/heldout_roster.json").write_text(json.dumps([r for r in out if r["split"]=="holdout"],ensure_ascii=False))
    (ROOT/"manifests/source_inputs.json").write_text(json.dumps(dict(sources=lock,cutoff_old_s=cutoff,
          historical_eligible=Counter(r["stratum"] for r in choices),discovery_n=len(batches),heldout_n=len(out)-len(batches)),indent=2)+"\n")
    print("selection",len(batches),len(out)-len(batches),Counter((r["stratum"],r["history_status"]) for r in batches), flush=True)
if __name__=="__main__":select()
