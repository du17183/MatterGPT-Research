"""Paired EAML physical endpoints, certified orbit hits, and isolated D4 views."""
from collections import defaultdict,Counter
import csv
import json
from pathlib import Path
from time import perf_counter
import numpy as np
from pymatgen.core import Structure
from reference65 import matcher
from select111 import take
from scipy.stats import linregress
from gain179 import signed_records
from edges123 import parse_raw
import summary_metrics as sm
from common251 import *

def viewkey(a,e):
    return key(tuple(a),signed_records(e))

def pairs_against_train():
    out=set()
    corpus=list(read_rows())
    for i in np.load(LABELS)["Train"]:
        row=corpus[i]
        e=arr_edges(row["raw_edges"])
        out.add(viewkey(row["atoms"],e))
    return out

def geometry_data(folder):
    raw={r["row_id"]:r for r in map(json.loads,(folder/"raw.jsonl").open())}
    groups=load(folder/"pools.json")
    geo={r["row_id"]:r["geometry"] for r in load(folder/"evaluation/work/endpoint_records.json")}
    assert len(raw)==len(geo)==sum(len(p["rows"]) for p in groups)
    return raw,groups,geo

def main():
    cfg_threads(4)
    start=perf_counter()
    root=D/"eaml/discovery"
    sm.D=root
    raw,groups,geo=geometry_data(root)
    assert len(raw)==864
    e3={r["geom_sha"]:Structure.from_dict(load(Path(geo[r["id"]]["structure_json"]))) for p in groups
        for r in p["rows"] if r["valid"]}
    novelty=sm.references(e3,matcher())
    lookup=pairs_against_train()
    exact=defaultdict(set)
    for r in load(D/"eaml_orbits.json"):
        if r["eligible"] and r["split"]=="Train":
            for j,p in enumerate(r["tokens"]):
                exact[key(p)].add("canonical" if j==0 else "alternative")
    per_target=[]
    d4_paths=[]
    for p in groups:
        for a in p["rows"]:
            st=e3.get(a["geom_sha"])
            a["novel"]=novelty[a["geom_sha"]] if st is not None else None
            a["reduced_composition"]=st.composition.reduced_formula if st is not None else None
        record=sm.stats(p,list(range(len(p["rows"]))),raw)
        result=Counter()
        result_ids=[]
        for r in p["rows"]:
            ref=raw[r["id"]]
            hits=exact.get(key(ref["tokens"]+[ar.EOS]),set()) if ref["terminal"]=="EOS" else set()
            repeated=False
            if ref["native_pass"]:
                a,e,h=parse_raw(ref["raw_slices"])
                repeated=viewkey(a,e) in lookup
            result.update(dict(orbit_canonical="canonical" in hits, orbit_alternative="alternative" in hits,
                graph_fixed_order_train_match=repeated, e3_train_match=r["valid"] and r["novel"] is False,
                parsed_native=ref["native_pass"]))
            result_ids.append(dict(id=r["id"],certified_text_hit=sorted(hits), fixed_order_graph_match=repeated,
                                   structure_library_novel=r["novel"]))
        record.update({k:int(v) for k,v in result.items()})
        per_target.append(record)
        if p["policy"]=="E3":
            for tag in ("D2","D4"):
                ids,path=take(p["rows"],p["distance"],tag,4,p["seed"],p["target_id"])
                rr=sm.stats(p,ids,raw)
                rr.update(dict(arm="E3_"+tag,**{k:None for k in result}))
                per_target.append(rr)
                d4_paths.append(dict(target=p["target_id"],method=tag,selection=path,ids=ids))
        p.update(orbit_membership=result_ids)
    write_csv(root/"per_target.csv",per_target)
    dump(root/"pools_with_novelty.json",groups)
    dump(root/"D4_paths.json",d4_paths)
    summary={}
    by=defaultdict(list)
    for r in per_target:
        by[r["arm"]].append(r)
    per_record=("orbit_canonical","orbit_alternative","graph_fixed_order_train_match","e3_train_match","parsed_native")
    for a,rr in by.items():
        n=sum(r["n"] for r in rr)
        row=dict(n=n)
        for k in sm.RATES+per_record:
            vals=[p[k] for p in rr if p[k] is not None]
            row[k]=sum(vals)/n if vals else None
        for k in ("geometry","samecomp_geometry","mean_tokens","eform_mae","gap_mae","clusters"):
            row[k]=sm.mean(r[k] for r in rr)
        for v,target in (("mean_e","target_e"),("mean_gap","target_gap")):
            q=[(r[target],r[v]) for r in rr if r[v] is not None]
            row[v+"_descriptive_response_slope"]=float(linregress(*zip(*q)).slope) if len(q)>1 else None
        summary[a]=row
    comp={}
    training=load(D/"eaml/training/receipt.json")
    ids=list(map(int,training["held_ids"]))
    logmass={}
    for arm in ("B1","E0","E1","E2","E3","E4","E5","E6","E7"):
        m=np.load(D/"eaml/training"/f"{arm}_log_p.npy")
        logmass[arm]=np.logaddexp.reduce(m,axis=1)
    boot=np.random.default_rng(251255).integers(0,len(ids),size=(15000,len(ids)))
    like=[]
    for ref in ("B1","E0","E1","E2","E4","E5","E6","E7"):
        u=logmass["E3"]-logmass[ref]
        lo,hi=np.quantile(u[boot].mean(-1),[.025,.975])
        like.append(dict(candidate="E3",ref=ref,n=len(u),mean_log_mass_gain=float(u.mean()),ci_lo=float(lo),ci_hi=float(hi)))
    write_csv(B/"P252_EAML_Held_Likelihood_Contrasts.csv",like)
    pairs=[("E3",b) for b in ("B1","E0","E1","E2","E4","E5","E6","E7")]+[("E3_D4","E3_D2")]
    for a,b in pairs:
        comp[f"{a}-{b}"]={k:sm.paired(by[a],by[b],k) for k in sm.METRICS}
    primary=sorted((comp[f"E3-{b}"]["unique"]["p"],b) for b in ("E1","E2","E7"))
    adjusted=0.
    for k,(p,b) in enumerate(primary):
        adjusted=max(adjusted,min((len(primary)-k)*p,1.))
        comp[f"E3-{b}"]["unique"]["holm_p"]=adjusted
    gate={}
    for b in ("E1","E2","E7"):
        compa=comp[f"E3-{b}"]
        u=compa["unique"]
        a2=summary["E3"]["samecomp_geometry"]
        b2=summary[b]["samecomp_geometry"]
        gate[b]=dict(minimum_3pp=u["diff"]>=.03,interval_lo_gt_zero=u["ci"][0]>0.,holm=u["holm_p"]<=.05,
             reasonable=compa["reasonable"]["diff"]>=-.02,joint=compa["joint"]["diff"]>=-.02,
             c2=compa["c2"]["diff"]>=-.02,novel=compa["novel"]["diff"]>=-.02,
             samecomp=None if a2 is None or b2 is None else a2>=.95*b2)
    advanced=bool(all(all(rec.values()) for rec in gate.values()))
    outcome=dict(go=advanced,arms=summary,cmp=comp,gate=gate,seconds=perf_counter()-start,n_targets=12,
         structural_identity="P96 E3 matching plus separate exact certified orbit and fixed atom order E2 witness; no full equivalence class coverage")
    dump(B/"eaml_pilot_decision.json",outcome)
    write_csv(B/"P252_Paired_Effects.csv",[dict(comparison=k,metric=m,point=v["diff"],
       ci_lo=v["ci"][0],ci_hi=v["ci"][1],n_target=v["n"],wtl=v["wtl"],p=v["p"],
       holm_p=v.get("holm_p")) for k,q in comp.items() for m,v in q.items()])
    print("EAML release",advanced,gate,flush=True)
if __name__=="__main__":
    main()
