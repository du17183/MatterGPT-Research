"""Freeze independent raw/graph/equivalence-group splits without running any reconstruction."""
import csv
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
E=ROOT.parent
OLD=E/"P314_P337_p96_reconstruction_optimization"
P95=E/"P95_reconstruction_property_bottleneck_attribution/manifests/history_rows.json"
P96=E/"P96_component_aware_backend_repair/data/P96_historical_8100_results.csv"
P6=Path("@EARLY_EXPERIMENTS_ROOT@/20261121_compute-1_sli2cry_p6")

def sh(v):return sha256(v.encode()).hexdigest()
def read(p):return json.loads(p.read_text())
def dump(p,data):
    with p.open("x") as f:json.dump(data,f,ensure_ascii=False,indent=2)
def check(p):
    root=p.parents[1]
    wanted=dict((f.strip(),d) for d,f in (ln.split("  ",1) for ln in (root/"SHA256SUMS").read_text().splitlines()))
    val=sha256(p.read_bytes()).hexdigest()
    assert wanted[p.relative_to(root).as_posix()]==val
    return val
def identity(q):
    return [k+":"+str(q[k]) for k in ("input_sha","graph_sha","e2") if q.get(k)]
def main():
    old=read(OLD/"manifests/discovery.json")+read(OLD/"manifests/heldout_roster.json")
    seen={k for r in old for k in identity(r)}
    pars={q["id"]:q for q in read(P95)}
    hist=list(csv.DictReader(P96.open()))
    assert set(pars)=={r["id"] for r in hist} and len(pars)==len(hist)==8100
    pool=[];bc=Counter()
    boundary=read(OLD/"manifests/source_inputs.json")["cutoff_old_s"]
    for r in hist:
        q=pars[r["id"]]
        raw=q["raw"]; raw_sha=sh(raw)
        assert raw_sha==r["input_sha256"]
        if not (q.get("normal_readout") and q.get("nodes_exact") and q.get("reconstruction_rng_seed") is not None):
            continue
        sec=float(q["reconstruct_wall"] or 0)
        ok=(r["status"]=="UNIQUE_CIF" and q.get("relax_converged") is not False)
        stratum=("fast" if sec<=boundary else "slow") if ok else "failure"
        z=dict(request=r["id"],stratum=stratum,n=int(q["nodes_exact"]),m=int(q["edges_exact"] or 0),
               rank=q.get("pooled_voltage_rank") or 0,parallel=q.get("parallel_edges") or 0,
               family=q.get("quotient_components") or 0,reason=q.get("failure_attribution") or r["status"],
               history_status=r["status"],history_wall=sec,input_sha=raw_sha,graph_sha=r["graph_sha"] or q.get("parser_hash") or raw_sha,
               e2=r["e2_group"],seed=int(q["reconstruction_rng_seed"]),index=int(q["index"]),raw=raw)
        bc[z["history_status"]]+=1
        pool.append(z)
    for panel,lengths in [("development",{"fast":8,"slow":8,"failure":8}),("sealed",{"fast":22,"slow":21,"failure":21})]:
        chosen=[]
        for k,n in lengths.items():
            weights=Counter()
            available=[x for x in pool if x["stratum"]==k and not set(identity(x))&seen]
            for i in range(n):
                eligible=[x for x in available if not set(identity(x))&seen]
                if i<2 and k=="failure":
                    t=[x for x in eligible if "timeout" in (x["reason"]+" "+x["history_status"]).lower()]
                    eligible=t or eligible
                def tokens(x):
                    return [x["n"]//4,x["m"]//30,x["parallel"]//10,x["rank"],x["family"],x["reason"],
                            min(int(x["history_wall"]//3),10),x["request"].split(":")[0]]
                def preference(x):
                    return (sum(weights[(i,y)] for i,y in enumerate(tokens(x))),sh("338342:"+panel+":"+x["request"]))
                x=min(eligible,key=preference)
                seen.update(identity(x))
                weights.update(enumerate(tokens(x)))
                chosen.append(dict(x,case_id=f"{panel[0]}_{k}_{i:02}",warm=(i<4 and panel=="development")))
        dump(ROOT/"manifests"/f"{panel}.json",chosen)
    dump(ROOT/"manifests/roster_provenance.json",dict(p95=check(P95),p96=check(P96),available=dict(bc),
         previous_count=len(old),selection_sha=sha256(Path(__file__).read_bytes()).hexdigest()))
if __name__=="__main__":main()
