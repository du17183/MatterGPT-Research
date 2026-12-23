"""Paired target-level endpoint statistics and exact-source reference novelty."""
from collections import Counter,defaultdict
from itertools import combinations
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path
from time import perf_counter

import numpy as np
from pymatgen.core import Composition,Structure
from reference65 import matcher,pair
from select111 import take
from scipy.stats import linregress

ROOT=Path(__file__).resolve().parents[1]
A=ROOT/"P225_shared_audit"
D=ROOT/"data/discovery"
E=ROOT.parent

def read(p):
    return json.loads(p.read_text())

def write(p,value):
    with p.open("x") as f:
        json.dump(value,f,allow_nan=False,ensure_ascii=False,indent=2)
        f.write("\n")

def emit(p,rows):
    with p.open("x",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def mean(values):
    values=[v for v in values if v is not None]
    return float(np.mean(values)) if values else None

def references(generated, model):
    """Only compare compositions which overlap the exact frozen training source."""
    match_start=perf_counter()
    with (A/"Train_manifest.csv").open() as f:
        trs={r["material_id"]:r["cif_sha256"] for r in csv.DictReader(f)}
    by_comp=defaultdict(list)
    comps={st.composition.reduced_formula for st in generated.values()}
    snapshot=E/"P141_P145_transformer_property_learning/data/dataset_A_snapshot.jsonl.gz"
    source=defaultdict(dict)
    with gzip.open(snapshot,"rt") as f:
        for row in map(json.loads,f):
            if row["id"] not in trs:
                continue
            assert row["cif_sha"]==trs[row["id"]]
            if not row.get("composition"):
                continue
            parts={a:int(q) for a,q in (s.split(":") for s in row["composition"].split())}
            formula=Composition(parts).reduced_formula
            if formula in comps:
                source[row["source_cif_path"]][int(row["source_cif_row"])]=(row,formula)
    errors=[]
    known={}
    for fn,indices in source.items():
        path=E.parent/fn
        with path.open(newline="") as f:
            for i,r in enumerate(csv.DictReader(f)):
                if i not in indices:
                    continue
                info,formula=indices[i]
                assert hashlib.sha256(r["cif"].encode()).hexdigest()==info["cif_sha"]
                try:
                    st=Structure.from_str(r["cif"],fmt="cif")
                    if st.composition.reduced_formula != formula:
                        raise ValueError("parsed composition mismatches reference")
                except (ValueError,TypeError,ArithmeticError,AttributeError) as err:
                    errors.append(dict(reference=info["id"],formula=formula,error=repr(err)))
                    continue
                by_comp[formula].append((info["id"],st))
                known[info["id"]]=True
    decisions={}
    match_calls=0
    for ident,structure in generated.items():
        formula=structure.composition.reduced_formula
        missing=any(r["formula"]==formula for r in errors if "formula" in r)
        verdict=None if missing else True
        for ref, other in by_comp[formula]:
            match_calls+=1
            try:
                matched,oneway=pair(model,other,structure)
                if matched:
                    verdict=False
                    break
                if oneway:
                    errors.append(dict(reference=ref,output=ident,formula=formula,error="one directional matcher"))
                    verdict=None
            except (ValueError,TypeError,RuntimeError,ArithmeticError) as err:
                errors.append(dict(reference=ref,output=ident,formula=formula,error=repr(err)))
                verdict=None
        decisions[ident]=verdict
    write(D/"novelty_receipt.json",dict(references_in_train_manifest=len(trs),matched_composition_references=len(known),
        structures=len(generated),eval_calls=match_calls,seconds=perf_counter()-match_start,errors=errors,
        label="novel relative to the certified P195 training snapshot, no external database claim"))
    return decisions

def stats(pool,ids,original):
    rows=[pool["rows"][j] for j in ids]
    n=len(ids)
    val=[r for r in rows if r["valid"]]
    duplicates=len(val)-len({r["e3"] for r in val})
    e3=len(val)-duplicates
    unique_joint=len({r["e3"] for r in val if r["joint"]})
    pairs=list(combinations(ids,2))
    ss=[(j,k) for j,k in pairs if pool["rows"][j]["valid"] and pool["rows"][k]["valid"] and
        pool["rows"][j]["reduced_composition"]==pool["rows"][k]["reduced_composition"]
        and pool["rows"][j]["fingerprint"] and pool["rows"][k]["fingerprint"]]
    raw=[original[r["id"]] for r in rows]
    head=dict(target=pool["target_id"],arm=pool["policy"],n=n,
          c2=sum(r["c2_pass"] for r in raw), native=sum(r["native_pass"] for r in raw),
          parsed=sum(bool(r["parsed"]) for r in rows),reasonable=len(val),unique=e3,duplicates=duplicates,
          novel=sum(r["novel"] is True for r in val),novel_unresolved=sum(r["novel"] is None for r in val),
          joint_unique=unique_joint,relaxed=sum(bool(r["relax"]) for r in rows),
          clusters=len({r["cluster"] for r in val if "cluster" in r}),
          geometry=mean(pool["distance"][j][k] for j,k in pairs),
          samecomp_geometry=mean(pool["distance"][j][k] for j,k in ss),samecomp_pairs=len(ss),
          mean_tokens=mean(r["logical_tokens"] for r in raw),mean_e=mean(r["eform"] for r in val),
          mean_gap=mean(r["gap"] for r in val),target_e=rows[0]["target"],target_gap=rows[0]["reference_gap"],
          eform_mae=mean(r["eform_error"] for r in rows),gap_mae=mean(r["gap_error"] for r in rows),
          eform_evaluated=sum(r["eform_error"] is not None for r in rows),
          gap_evaluated=sum(r["gap_error"] is not None for r in rows))
    for k in ("eform_hit","gap_hit","joint"):
        head[k]=sum(r[k] for r in rows)
    return head

def paired(a,b,k):
    aa={r["target"]:r for r in a}
    bb={r["target"]:r for r in b}
    assert set(aa)==set(bb)
    use=[]
    for t in sorted(aa):
        x,y=aa[t][k],bb[t][k]
        if x is not None and y is not None:
            use.append(x/aa[t]["n"]-y/bb[t]["n"] if k in RATES else x-y)
    if not use:
        return dict(diff=None,ci=[None,None],n=0,wtl=[0,0,0],p=None)
    d=np.asarray(use)
    iii=np.random.default_rng(225246).integers(0,len(d),size=(20000,len(d)))
    ci=np.quantile(d[iii].mean(-1),[.025,.975]).tolist()
    if len(d)>16:
        raise ValueError("use Monte Carlo for more targets")
    null=(2*((np.arange(2**len(d))[:,None]>>np.arange(len(d)))&1)-1)@d/len(d)
    p=float((np.abs(null)>=abs(d.mean())-1e-12).mean())
    return dict(diff=float(d.mean()),ci=ci,n=len(d),wtl=[int((d>1e-12).sum()),int((abs(d)<=1e-12).sum()),int((d<-1e-12).sum())],p=p)

RATES=("c2","native","parsed","reasonable","unique","duplicates","novel","joint_unique","relaxed","eform_hit","gap_hit","joint")
METRICS=RATES+("geometry","samecomp_geometry","eform_mae","gap_mae","mean_tokens","clusters")

def main():
    started=perf_counter()
    raw={x["row_id"]:x for x in map(json.loads,(D/"raw.jsonl").open())}
    pools=read(D/"pools.json")
    geom={r["row_id"]:r["geometry"] for r in read(D/"evaluation/work/endpoint_records.json")}
    assert len(raw)==len(geom)==sum(len(p["rows"]) for p in pools)
    model=matcher()
    valid={q["geom_sha"]:Structure.from_dict(read(Path(geom[q["id"]]["structure_json"])))
           for p in pools for q in p["rows"] if q["valid"]}
    novelty=references(valid,model)
    all_records=[]
    base_choices=[]
    for pool in pools:
        for row in pool["rows"]:
            st=valid.get(row["geom_sha"])
            row["novel"]=novelty[row["geom_sha"]] if st is not None else None
            row["reduced_composition"]=st.composition.reduced_formula if st is not None else None
        all_records.append(stats(pool,list(range(len(pool["rows"]))),raw))
        if pool["policy"]=="B1":
            # Exact frozen D2/D4 selection from the same eight requests.
            for mode in ("D2","D4"):
                i,path=take(pool["rows"],pool["distance"],mode,4,pool["seed"],pool["target_id"])
                chosen=stats(pool,i,raw)|dict(arm="B2_"+mode)
                all_records.append(chosen)
                base_choices.append(dict(target=pool["target_id"],method=mode,chosen=i,steps=path))
    write(D/"pools_with_novelty.json",pools)
    write(D/"D2_D4_choices.json",base_choices)
    emit(D/"per_target.csv",all_records)
    groups=defaultdict(list)
    for r in all_records:
        groups[r["arm"]].append(r)
    report={}
    rec=read(D/"generation_receipt.json")
    geometry=read(D/"evaluation/work/geometry_receipt.json")
    for g,rr in groups.items():
        n=sum(r["n"] for r in rr)
        gg={k:sum(r[k] for r in rr)/n for k in RATES}
        measured=next((r for r in rec["arms"] if r["arm"]==g),None)
        if measured:
            w=geometry["arm_wall"].get(f"discovery:{g}",{})
            secs=measured["wall_s"]+w.get("wall_s",0.)
            counts=Counter(s["terminal"] for s in raw.values() if s["arm"]==g)
            gg.update(generation_s=measured["wall_s"],forwards=measured["forwards"],row_steps=measured["row_steps"],
                tokens_sec=sum(s["logical_tokens"] for s in raw.values() if s["arm"]==g)/measured["wall_s"],
                recon_campaign_incremental_s=w.get("wall_s"), stop_counts=dict(counts),
                novel_and_reasonable=sum(r["novel"] for r in rr),novel_unresolved=sum(r["novel_unresolved"] for r in rr),
                reasonable_unique_per_min_without_proxies=gg["unique"]*n*60/secs)
        else:
            gg.update(scope="same B1 candidates; 4 output slots only, full candidate cost unchanged")
        response={}
        for a,b in (("mean_e","target_e"),("mean_gap","target_gap")):
            z=[(r[b],r[a]) for r in rr if r[a] is not None]
            slope=float(linregress(*zip(*z)).slope) if len(z)>1 else None
            response[a]=dict(n=len(z),offset_association_slope=slope,
                             causal_or_permuted_generation="NOT_RUN")
        report[g]=gg|{k:mean(r[k] for r in rr) for k in METRICS if k not in RATES}|dict(
            requests_or_output_slots=n,reasonable_count=sum(r["reasonable"] for r in rr),per_arm_endpoint_count=n,
            eform_evaluated=sum(r["eform_evaluated"] for r in rr),gap_evaluated=sum(r["gap_evaluated"] for r in rr),
            valid_denominator={k:(sum(r[k] for r in rr)/sum(r["reasonable"] for r in rr)) if gg["reasonable"] else None
               for k in ("unique","joint","eform_hit","gap_hit","novel")},
            property_response=response)
    compare={}
    intended=(("B1","B0"),("B3","B1"),("I12","B4"),("I12","B3"),("I13","B3"),("B2_D4","B2_D2"))
    for a,b in intended:
        compare[f"{a}-{b}"]={k:paired(groups[a],groups[b],k) for k in METRICS}
    nominal=sorted((compare[k]["unique"]["p"],k) for k in ("I12-B4","I13-B3"))
    bound=0.
    for j,(v,k) in enumerate(nominal):
        bound=max(bound,min(1.,(len(nominal)-j)*v))
        compare[k]["unique"]["holm_p"]=bound
    gates={}
    for c,b in (("I12","B4"),("I13","B3")):
        cmp=compare[f"{c}-{b}"]
        d=cmp["unique"]
        same=report[c]["samecomp_geometry"]
        same_ref=report[b]["samecomp_geometry"]
        checks=dict(point=d["diff"]>=.03,ci_lower=d["ci"][0]>0,holm=d["holm_p"]<=.05,
                    reasonable=cmp["reasonable"]["diff"]>=-.02,
                    eform=cmp["eform_hit"]["diff"]>=-.02,gap=cmp["gap_hit"]["diff"]>=-.02,
                    samecomp=None if same is None or same_ref is None else same>=.95*same_ref)
        gates[c]=dict(checks=checks,status="PILOT_GO" if all(checks.values()) else "STOP_AT_PILOT")
    emit(D/"paired_metrics.csv",[dict(comparison=k,metric=m,estimate=v["diff"],ci_lo=v["ci"][0],ci_hi=v["ci"][1],
                 target_n=v["n"],wins=v["wtl"][0],ties=v["wtl"][1],losses=v["wtl"][2],p=v["p"],holm_p=v.get("holm_p"))
                for k,kv in compare.items() for m,v in kv.items()])
    write(D/"statistics.json",dict(arms=report,comparisons=compare,gates=gates,seed=225246,repeat=20000,
       seconds=perf_counter()-started, target_is_unit=True, inference_device="CPU",independent_generation="NOT_RUN",
       per_request_latency_p95="not measured (generation times captured by scheduling batch)"))

if __name__=="__main__":
    main()
