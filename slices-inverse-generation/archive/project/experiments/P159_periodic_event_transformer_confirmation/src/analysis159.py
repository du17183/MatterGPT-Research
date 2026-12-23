"""Independent-pool statistics, strict request pairing and cost accounting."""
from collections import Counter, defaultdict
from pathlib import Path
import re
import sys
import numpy as np

from core159 import ROOT,DATA,MAN,read,save,table,sha,csv_rows
from select111 import take
from codecs153 import C2,EOS,TOKENS,WINDOW
from mask30 import Prefix,Masks

BOOT=15920261203
B=20000
METRICS=(("RAW","valid"),("D4","valid"),("D4","eform_hit"),("D4","gap_hit"),("D4","joint"),("D4","unique_ratio"),("D4","geometry"))


def receipt_paths(stage):
    return [DATA/stage/n for n in ("per_target_metrics.csv","evaluation/work/geometry_receipt.json",
                 "evaluation/work/p0/receipt.json","evaluation/work/alignn/receipt.json","metric_receipt.json")]


def qualified(r):
    return bool(r["valid"] and r["joint"] and r["P0_error"] is not None and r["P0_error"]<=.35 and r["fingerprint"])


def pair_probability(a,b):
    delta=b-a
    return (int(np.sum(delta>1e-12)),int(np.sum(np.abs(delta)<=1e-12)),int(np.sum(delta< -1e-12)))


def paired_rows(a,b,tests,margin=None,measure="absolute"):
    a=np.asarray(a,dtype=float)
    b=np.asarray(b,dtype=float)
    assert len(a)==len(b) and len(a)>2 and np.isfinite(a).all() and np.isfinite(b).all()
    ix=np.random.default_rng(BOOT).integers(0,len(a),(B,len(a)),dtype=np.int32)
    aa=a[ix].mean(axis=1)
    bb=b[ix].mean(axis=1)
    v=bb-aa
    q=np.quantile(v,[.025,.975,.05/(2*tests),1-.05/(2*tests)])
    w=([None]*4 if (aa==0).any() else np.quantile(v/aa,[.025,.975,.05/(2*tests),1-.05/(2*tests)]).tolist())
    vals=dict(groups=len(a),mean_baseline=a.mean(),mean_event=b.mean(),median_baseline=np.median(a),median_event=np.median(b),
             sd_baseline=a.std(ddof=1),sd_event=b.std(ddof=1),
             sd_paired=np.std(b-a,ddof=1),absolute_event_minus_base=(b-a).mean(),
             relative_event_minus_base=(b.mean()-a.mean())/a.mean() if a.mean()!=0 else None,
             ci95_low=q[0],ci95_high=q[1],simultaneous_low=q[2],simultaneous_high=q[3],
             relative_ci95_low=w[0],relative_ci95_high=w[1],relative_simultaneous_low=w[2],relative_simultaneous_high=w[3],
             win=pair_probability(a,b)[0],tie=pair_probability(a,b)[1],loss=pair_probability(a,b)[2],
             configured_family_tests=tests)
    lb=w[2] if measure=="relative" else q[2]
    ub=w[3] if measure=="relative" else q[3]
    if margin is not None:
        vals.update(margin=margin,scale=measure,noninferiority=lb is not None and lb>=margin,
                    established_inferior=ub is not None and ub<margin)
    return vals


def evidence(stage,arm):
    q=DATA/stage
    raw=read(q/"generated.json")
    looks={r["record_id"]:r for r in raw if r["policy"]==arm}
    p=read(q/"pools.json")
    rows=list(csv_rows(q/"per_target_metrics.csv"))
    val={(r["target"],r["selection"]):r for r in rows if r["arm"]==arm}
    end=read(q/"evaluation/work/endpoint_records.json")
    e={r["row_id"]:r["geometry"] for r in end if r["policy"]==arm}
    rows=[]
    reasons=Counter()
    masks=Masks(C2)
    hashes=set(looks)
    for slot in p:
        if slot["policy"]!=arm:continue
        rs=slot["rows"]
        t=slot["target_id"]
        assert len(rs)==8 and set(r["id"] for r in rs)<=hashes
        route,select=take(rs,slot["distance"],"D4",3,slot["seed"],t)
        for sel in ("RAW","D4"):
            rr=dict(val[t,sel])
            ix=route if sel=="D4" else list(range(8))
            chosen=[rs[i] for i in ix]
            rr.update(qualified_unique_count=len({r["e3"] for r in chosen if qualified(r)}),
                      valid_unique_count=len({r["e3"] for r in chosen if r["valid"]}),total_valid_count=sum(r["valid"] for r in chosen),
                      original_slots=(3 if sel=="D4" else 8),empty_slots=(3 if sel=="D4" else 8)-len(ix),invalid_occupied_slots=sum(not r["valid"] for r in chosen),
                      qualified_unique_rate=len({r["e3"] for r in chosen if qualified(r)})/len(ix))
            rows.append(rr)
        for r in rs:
            gen=looks[r["id"]]
            g=e[r["id"]]
            trig=Prefix(C2)
            seq=gen["token_ids"][:gen["logical_tokens"]]
            for off,tok in enumerate(seq):
                if tok not in masks.allowed_ids(trig,WINDOW-off):
                    reasons[(gen["terminal"],g["status"],"FIRST_ILLEGAL_"+str(off))]+=1
                    break
                trig.append(TOKENS[tok])
            else:
                reasons[(gen["terminal"],g["status"],"no_illegal_observed")]+=1
    assert len(rows)//2*8==len(looks)
    pset={(x["request_id"],x["tape_sha256"],x["target_id"]) for x in looks.values()}
    return rows,reasons,pset


def main(scope,arms):
    out=ROOT/"P159D_generation_quality"
    stages={arm:f"{scope}_{arm}" for arm in arms}
    metrics={}
    trace=[]
    receipts=[]
    totals=[]
    paired_ids=[]
    o=[]
    for a,phase in stages.items():
        r,f,pset=evidence(phase,a)
        paired_ids.append(pset)
        metrics[a]={(x["target"],x["selection"]):x for x in r}
        trace.extend(r)
        totals.extend(dict(arm=a,terminal=k[0],geometry_status=k[1],c2_first_failure=k[2],n=v) for k,v in sorted(f.items()))
        _,g,p0,al,m=receipt_paths(phase)
        p=read(DATA/phase/"pipeline_wall_receipt.json")
        g,p0,al,m=map(read,(g,p0,al,m))
        tot=p["actual_end_to_end_wall_s"]
        lod=dict(arm=a,stage=phase,device=p["engine"],requests=g["input"],workers=g["workers"],
                 unique_attempted_reconstructions=g["unique_jobs"],cached_reconstruction_reuses=g["exact_work_reuse"],
                 recon_s=g["seconds"],p0_s=p0["wall_s"],alignn_s=al["wall_s"],structural_metrics_s=m["seconds"],
                 p0_failed=p0["failed"],alignn_failed=al["failed"],**p)
        tim=list(csv_rows(DATA/phase/(a+"_timing.csv")))
        lod.update(model_measured_s=sum(float(t["wall_s"]) for t in tim))
        receipts.append(lod)
        for sel in ("RAW","D4"):
            x=[s for s in r if s["selection"]==sel]
            o.append(dict(arm=a,selection=sel,device=p["engine"],targets=len(x),wall_s=tot,
                raw_request_per_min=g["input"]*60/tot,prediction_species_scope="P0/ALIGNN",
                native_legal_graph_per_min=sum(float(s["native"])*int(s["original_slots"]) for s in x)*60/tot,
                reasonable_cif_per_min=sum(s["total_valid_count"] for s in x)*60/tot,
                total_valid=sum(s["total_valid_count"] for s in x),
                total_valid_unique_per_composition=sum(s["valid_unique_count"] for s in x),
                total_qualified_unique_per_composition=sum(s["qualified_unique_count"] for s in x),
                valid_unique_per_min=sum(s["valid_unique_count"] for s in x)*60/tot,
                qualified_unique_per_min=sum(s["qualified_unique_count"] for s in x)*60/tot,
                model_only_qualified_unique_per_min=sum(s["qualified_unique_count"] for s in x)*60/lod["model_measured_s"]))
    assert len({frozenset(r) for r in paired_ids})==1
    diffs=[]
    groups=sorted({x["target"] for x in trace})
    assert len(groups)==len({x["composition"] for x in trace})
    for ctrl in ("B1","B4","B0","B2","BW","B5"):
        if ctrl not in arms:continue
        tests=14 if ctrl in ("B1","B4") else 7
        for sel,metric in METRICS:
            q=[float(metrics[ctrl][g,sel][metric]) for g in groups]
            w=[float(metrics["B3"][g,sel][metric]) for g in groups]
            diffs.append(dict(reference=ctrl,event="B3",level=sel,metric=metric,
                              **paired_rows(q,w,tests,-.05 if metric=="geometry" else -.02,"relative" if metric=="geometry" else "absolute")))
    stratum=[]
    targs={x["target_id"]:x for x in read(MAN/"selected_targets.json")}
    for t in targs.values():
        t["length_bucket"]=np.digitize(t["seq_len"],[96,192])
        t["edge_bucket"]=np.digitize(t["source_edges"],[25,60])
        t["event_bucket"]=np.digitize(t["event_len"],[48,90])
        t["species_count"]=len(t["composition"].split())
    for k in ("size_stratum","property_stratum","high_density","high_multiedge","length_bucket","edge_bucket","event_bucket","species_count"):
        for v in sorted({targs[i][k] for i in groups}):
            sub=[i for i in groups if targs[i][k]==v]
            if len(sub)<4:continue
            for sel,metric in (("RAW","valid"),("D4","geometry"),("D4","joint")):
                q=[float(metrics["B1"][g,sel][metric]) for g in sub]
                w=[float(metrics["B3"][g,sel][metric]) for g in sub]
                stratum.append(dict(kind=k,value=v,level=sel,metric=metric,exploratory=True,**paired_rows(q,w,1)))
    import os
    name=os.environ.get("P159_ANALYSIS_SUFFIX","")
    root=out/(scope+name)
    root.mkdir()
    table(root/"Paired_Quality.csv",diffs)
    table(root/"Per_Target_Quality.csv",trace)
    table(root/"Stratified_Descriptive_Quality.csv",stratum)
    table(root/"Failure_C2_Rows.csv",totals)
    table(root/"End_to_End_Walls.csv",receipts)
    table(root/"Throughput.csv",o)
    print(root,len(groups),arms,flush=True)


if __name__=="__main__":main(sys.argv[1],sys.argv[2:])
