"""Shared target-level inference for discovery pilots and frozen evaluator artifacts."""
from collections import defaultdict
import csv
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
from pymatgen.core import Structure
from scipy.stats import linregress
from reference65 import matcher
from select111 import take
import summary_metrics as sm
from common256 import *

RATES=sm.RATES
METRICS=sm.METRICS

def paired(a,b,k):
    aa={r["target"]:r for r in a}; bb={r["target"]:r for r in b}
    assert set(aa)==set(bb)
    d=[]
    for t,x in sorted(aa.items()):
        y=bb[t]
        if x[k] is not None and y[k] is not None:
            d.append(x[k]/x["n"]-y[k]/y["n"] if k in RATES else x[k]-y[k])
    if not d:
        return dict(diff=None,ci=[None,None],n=0,wtl=[0,0,0],p=None)
    z=np.array(d)
    B=np.random.default_rng(256260).integers(0,len(z),size=(20000,len(z)))
    ci=np.quantile(z[B].mean(-1),[.025,.975]).tolist()
    null=(2*((np.arange(2**len(z))[:,None]>>np.arange(len(z)))&1)-1)@z/len(z)
    p=float((np.abs(null)>=abs(z.mean())-1e-12).mean())
    return dict(diff=float(z.mean()),ci=ci,n=len(z),wtl=[int((z>1e-12).sum()),int((abs(z)<=1e-12).sum()),
         int((z<-1e-12).sum())],p=p)

def assess(folder,candidate,main_baselines,effect_thresholds,report_dir,label,quality_set,recover=None,d4=False):
    started=perf_counter()
    sm.D=folder
    raw={x["row_id"]:x for x in map(json.loads,(folder/"raw.jsonl").open())}
    end={x["row_id"]:x["geometry"] for x in load(folder/"evaluation/work/endpoint_records.json")}
    pools=load(folder/"pools.json")
    assert len(raw)==len(end)==sum(len(p["rows"]) for p in pools)
    valid={q["geom_sha"]:Structure.from_dict(load(Path(end[q["id"]]["structure_json"])))
           for p in pools for q in p["rows"] if q["valid"]}
    novelty=sm.references(valid,matcher())
    per_target=[]
    selection=[]
    by=defaultdict(list)
    for p in pools:
        for q in p["rows"]:
            st=valid.get(q["geom_sha"])
            q["novel"]=novelty[q["geom_sha"]] if st is not None else None
            q["reduced_composition"]=st.composition.reduced_formula if st is not None else None
        ids=list(range(len(p["rows"])))
        r=sm.stats(p,ids,raw)
        per_target.append(r)
        by[r["arm"]].append(r)
        if d4 and p["policy"]==candidate:
            for gold in ("D2","D4"):
                choices,reasons=take(p["rows"],p["distance"],gold,4,p["seed"],p["target_id"])
                row=sm.stats(p,choices,raw)|dict(arm=candidate+"_"+gold)
                by[row["arm"]].append(row)
                per_target.append(row)
                selection.append(dict(target=p["target_id"],selector=gold,indices=choices,trace=reasons))
    write_csv(folder/"per_target.csv",per_target)
    dump(folder/"pools_with_novelty.json",pools)
    if selection:
        dump(folder/"selector_traces.json",selection)
    result={}
    for a,rr in by.items():
        n=sum(r["n"] for r in rr)
        report={k:sum(r[k] for r in rr)/n for k in RATES}
        report |= {k:sm.mean(r[k] for r in rr) for k in METRICS if k not in RATES}
        report.update(requests=n,reasonable_if_emitted=sum(r["reasonable"] for r in rr),
            proxy_e_n=sum(r["eform_evaluated"] for r in rr),proxy_gap_n=sum(r["gap_evaluated"] for r in rr))
        report.update(novelty_unresolved=sum(r["novel_unresolved"] for r in rr))
        cells=[r for p in pools if p["policy"]==a for r in p["rows"] if r["valid"]]
        comp=defaultdict(int)
        for r in cells:
            comp[r["reduced_composition"]]+=1
        report["composition_unique"]=len(comp) if cells else None
        report["composition_max_share"]=max(comp.values())/len(cells) if cells else None
        for x,y in (("target_e","mean_e"),("target_gap","mean_gap")):
            v=[(r[x],r[y]) for r in rr if r[y] is not None]
            report[x+"_observed_slope"]=float(linregress(*zip(*v)).slope) if len(set(t[0] for t in v))>1 else None
        result[a]=report
    pairs={f"{candidate}-{b}":{k:paired(by[candidate],by[b],k) for k in METRICS}
           for b in by if b!=candidate and not b.endswith(("_D2","_D4"))}
    if d4:
        pairs[candidate+"_D4 - "+candidate+"_D2"]={k:paired(by[candidate+"_D4"],by[candidate+"_D2"],k) for k in METRICS}
    tests=sorted((pairs[f"{candidate}-{b}"]["unique"]["p"],b) for b in main_baselines)
    adjust=0.
    for i,(p,b) in enumerate(tests):
        adjust=max(adjust,min(1.,p*(len(tests)-i)))
        pairs[f"{candidate}-{b}"]["unique"]["holm_p"]=adjust
    guards=defaultdict(dict)
    for b in main_baselines:
        d=pairs[f"{candidate}-{b}"]["unique"]
        guards[b]|=dict(point=d["diff"]>=effect_thresholds[b],lower=d["ci"][0]>0,holm=d["holm_p"]<=.05)
    for b in quality_set:
        k=pairs[f"{candidate}-{b}"]
        guards[b]|={m:k[m]["diff"]>=-.02 for m in ("reasonable","unique","eform_hit","gap_hit","joint","novel")}
        d0=result[b]["samecomp_geometry"];d1=result[candidate]["samecomp_geometry"]
        guards[b]["samecomp"]=None if d0 is None or d1 is None else d1>=.95*d0
    if recover:
        k=pairs[f"{candidate}-{recover}"]["eform_hit"]
        guards[recover]|=dict(eform_repaired=k["diff"]>=.02 and k["ci"][0]>0)
    go=all(all(v.values()) for v in guards.values())
    out=dict(go=go,arms=result,comparisons=pairs,guards=dict(guards),seconds=perf_counter()-started,
         cohort="Single seed mixed-property development targets, failure denominator fixed",gpu_h=0)
    dump(report_dir/f"{label}_gate.json",out)
    write_csv(report_dir/f"{label}_Generation_Results.csv",[dict(arm=k,**v) for k,v in result.items()])
    write_csv(report_dir/f"{label}_Paired_Effects.csv",[dict(comparison=k,metric=m,diff=v["diff"],lo=v["ci"][0],
        hi=v["ci"][1],n=v["n"],wtl=v["wtl"],p=v["p"],holm=v.get("holm_p")) for k,sub in pairs.items() for m,v in sub.items()])
    write_csv(report_dir/f"{label}_Quality_Guardrails.csv",[dict(control=k,guard=m,passed=v) for k,q in guards.items() for m,v in q.items()])
    print(label,go,guards,flush=True)
    return out

def main(which):
    start(2)
    if which=="apcl":
        refs=["A0","A0F","A3","A6"]
        assess(AP/"discovery","A5",refs,{"A0":.03,"A0F":.03,"A3":.01,"A6":.01},C,"P258",("A0","A0F"),"A1",True)
    elif which=="teacher":
        refs=["D1","KD3","KD4"]
        assess(KD/"discovery","KD5",refs,{k:.03 for k in refs},K,"P259",refs)
    else:
        raise ValueError(which)
if __name__=="__main__":
    main(sys.argv[1])
