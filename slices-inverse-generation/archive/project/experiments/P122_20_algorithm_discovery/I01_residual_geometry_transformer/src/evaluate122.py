"""Common held-out periodic, absolute structure, and cost evidence."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import os
import time
import warnings

import numpy as np
from pymatgen.core import Structure
from scipy.linalg import eigvalsh

from data122 import ROOT, AMFR, SOURCES, SIX, clean_cell, emit, equivalent, Graph, json_sha, jsonlines, make_matcher, pair, reference_graph, save, source_sha, symbols, translation_residual, wrap
from common121 import pbc_distance


def guard(f,h):
    if not np.isfinite(f).all() or not np.isfinite(h).all():
        raise ValueError("nonfinite structure")
    m = pbc_distance(f,h)
    cond = float(np.linalg.cond(h))
    volume = float(abs(np.linalg.det(h)) / len(f))
    return m,cond,volume,bool(m>=.75 and cond<=100 and 2<=volume<=150)


def evaluate(task):
    r,p=task
    row=dict(id=r["id"],composition=r["composition"],arm=p["arm"],n=len(r["symbols"]),
              model_s=p.get("model_s"),recorded_native_s=p.get("recorded_native_s"))
    st=time.perf_counter()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            f=np.asarray(p["F"]);h=np.asarray(p["H"]);hy=np.asarray(r["HY"])
            sy=p.get("symbols",r["symbols"])
            m,cond,volume,leg=guard(f,h)
            ref=Structure(hy,r["symbols"],r["Y"])
            pred=Structure(h,sy,f,to_unit_cell=True)
            roundtrip=Structure.from_str(pred.to(fmt="cif"),fmt="cif",primitive=False)
            parsed=Counter(symbols(roundtrip))==Counter(symbols(pred))
            if not parsed:
                raise ValueError("written CIF changed the atom multiset")
            mat=make_matcher(False)
            ft,asym=pair(ref,pred,mat)
            rms=mat.get_rms_dist(ref,pred) if ft else None
            q=Graph.from_edges(r["symbols"],r["edges"])
            g2=reference_graph(pred)
            eq=equivalent(q,g2,candidate_cap=6000,map_cap=2000).verdict
            position=cell=None
            if p.get("chart_registered",True):
                if tuple(sy)!=tuple(r["symbols"]):
                    raise ValueError("registered result changed site order")
                df=translation_residual(f-np.asarray(r["Y"]))
                position=float(np.square(df).mean()**.5)
                cell=float(np.square(np.log(eigvalsh(h@h.T,hy@hy.T))).mean()**.5)
            row.update(status="OK",fractional_rms=position,cell_metric=cell,match=ft,matcher_asym=asym,
                       matcher_rms_normalized=float(rms[0]) if rms else None,cif_parse=parsed,legality=leg,
                       minimum_A=m,volume_per_atom_A3=volume,condition=cond,e2=eq)
    except Exception as e:
        row.update(status="FAIL",legality=False,cif_parse=False,match=False,e2="NOT_EVALUABLE",error=repr(e))
    row["evaluation_s"]=time.perf_counter()-st
    return row


def p6_receipts():
    source=SIX/"optimization/optimize_raw.jsonl"
    inputs={x["id"]:x["input"] for x in jsonlines(SOURCES[3])}
    early={x["id"]:x for x in jsonlines(SOURCES[1])}
    out={}
    for p in jsonlines(source):
        if p["arm"]!="B2":
            continue
        mid=p["id"]; ctx=inputs[mid]
        same=json_sha(ctx["stage1"])==json_sha(early[mid]["stage1"])
        same=same and json_sha(ctx["stage2"])==json_sha(early[mid]["stage2"])
        if same and p["status"]=="FINISHED":
            out[mid]=p
    return out,dict(historical_receipt_sha=source_sha(source),registered=len(out),contexts=len(inputs))


def intervals(d, test_groups, key):
    changes={g:[] for g in test_groups}
    for row in d:
        changes[row["composition"]].append(row[key])
    b=[v for v in changes.values() if v]
    rng=np.random.default_rng(12207)
    sample=rng.integers(len(b),size=(4000,len(b)))
    c=np.array([sum(xs) for xs in b]);n=np.array([len(xs) for xs in b])
    return np.quantile(c[sample].sum(1)/n[sample].sum(1),[.025,.975]).tolist()


def compare(all_, cand, base, groups):
    x={r["id"]:r for r in all_[cand]}
    y={r["id"]:r for r in all_[base]}
    shared=x.keys()&y.keys()
    d=[]
    for k in sorted(shared):
        a=x[k];b=y[k]
        if a["status"]!="OK" or b["status"]!="OK" or a.get("fractional_rms") is None or b.get("fractional_rms") is None:
            continue
        d.append(dict(composition=a["composition"],frac=b["fractional_rms"]-a["fractional_rms"],
            cell=b["cell_metric"]-a["cell_metric"],base=b["fractional_rms"],
            legal=float(a["legality"])-float(b["legality"]),match=float(a["match"])-float(b["match"])))
    if not d:
        return dict(pairs=0,shared=len(shared))
    avg=lambda k:float(np.mean([r[k] for r in d]))
    den=avg("base")
    return dict(pairs=len(d),shared=len(shared),frac_delta=avg("frac"),frac_gain=avg("frac")/den if den>0 else None,
                frac_95_CI=intervals(d,groups,"frac"),cell_delta=avg("cell"),cell_95_CI=intervals(d,groups,"cell"),
                legality_delta=avg("legal"),match_delta=avg("match"))


def summarize(v):
    def avg(k):
        y=[x[k] for x in v if x.get(k) is not None]
        return float(np.mean(y)) if y else None
    count=Counter(r["e2"] for r in v)
    denom=len(v)
    return dict(n=denom,failed=sum(r["status"]!="OK" for r in v),fractional_rms=avg("fractional_rms"),
                cell_metric=avg("cell_metric"),match=sum(r["match"] for r in v),matcher_rms_normalized=avg("matcher_rms_normalized"),
                geometry_legal=sum(r["legality"] for r in v),cif_parse=sum(r["cif_parse"] for r in v),exact_graph=count["EQUAL"],
                graph_unknown=count["UNKNOWN"],e2_other=dict(count),min_distance_avg_A=avg("minimum_A"),
                volume_atom_avg_A3=avg("volume_per_atom_A3"),condition_avg=avg("condition"),
                model_mean_s=avg("model_s"),old_solver_or_pipeline_mean_s=avg("recorded_native_s"))


def main():
    st=time.perf_counter()
    out=ROOT/"data"/"train_001"
    rows={r["id"]:r for r in jsonlines(ROOT/"data/aligned.jsonl") if r["fold"]=="test"}
    src=jsonlines(out/"predictions.jsonl")
    t0={r["id"]:r for r in jsonlines(AMFR/"full_det_stage3.jsonl")}
    p6,msg=p6_receipts()
    keys=defaultdict(set)
    for y in src:keys[y["arm"]].add(y["id"])
    assert len(src)==len(rows)*5 and len(keys)==5 and all(value==set(rows) for value in keys.values())
    for mid,row in rows.items():
        src.extend([dict(id=mid,arm="Native_stage1",F=row["F0"],H=row["H0"],recorded_native_s=row["stage1_s"]),
                  dict(id=mid,arm="Native_stage12",F=row["F1"],H=row["H1"],recorded_native_s=row["stage12_s"])])
        s3=t0[mid]["endpoints"].get("B0")
        if s3:
            s=Structure.from_dict(s3)
            t=row["old_B0"]["routing_compute_seconds"]
            native_dt=row["stage12_s"]+t if t is not None else None
            src.append(dict(id=mid,arm="Native_full_archive",F=s.frac_coords,H=s.lattice.matrix,symbols=symbols(s),
                         recorded_native_s=native_dt,chart_registered=False))
        else:
            src.append(dict(id=mid,arm="Native_full_archive",F=[],H=[],chart_registered=False))
        if mid in p6:
            s=Structure.from_dict(p6[mid]["endpoint"])
            src.append(dict(id=mid,arm="P6_analytic_subset",F=s.frac_coords,H=clean_cell(s),symbols=symbols(s),
                         recorded_native_s=p6[mid]["stage2_measured_solver_handoff_s"]))
    jobs=((rows[s["id"]],s) for s in src)
    with ProcessPoolExecutor(max_workers=int(os.environ.get("P122_WORKERS","8"))) as ex:
        result=list(ex.map(evaluate,jobs,chunksize=3))
    emit(out/"metrics.csv",result)
    g=defaultdict(list)
    for a in result:g[a["arm"]].append(a)
    groups=sorted({r["composition"] for r in rows.values()})
    summaries={k:summarize(v) for k,v in g.items()}
    cand="T_residual"
    assess={k:compare(g,cand,k,groups) for k in ("T_direct","GNN_residual","GNN_direct","T_residual_no_edge","Native_stage1","Native_stage12") if k in g}
    if "P6_analytic_subset" in g:assess["P6_analytic_subset"]=compare(g,cand,"P6_analytic_subset",groups)
    main_arms=("T_direct","GNN_residual")
    gate=dict(all_pred=self_check(g,len(rows)),main_both=all(assess[k]["pairs"]==len(rows) and
            assess[k]["frac_gain"] is not None and assess[k]["frac_gain"]>=.05 and assess[k]["frac_95_CI"][0]>0 for k in main_arms),
              guard=all(min(assess[k]["legality_delta"],assess[k]["match_delta"])>=-.05
                         for k in main_arms if "legality_delta" in assess[k]),
              edge_point=assess.get("T_residual_no_edge",{}).get("frac_delta",0)>0)
    raw3=[r["old_B0"] for r in rows.values()]
    e=[r["energy_eV_atom"] for r in raw3 if r["energy_eV_atom"] is not None]
    f=[r["max_force"] for r in raw3 if r["max_force"] is not None]
    old=dict(n=len(raw3),qualified=sum(bool(r["qualified"]) for r in raw3),
             matched_legacy=sum(bool(r["match"]) for r in raw3),converged=sum(bool(r["converged"]) for r in raw3),
             energy_n=len(e),max_force_n=len(f),mean_energy=float(np.mean(e)) if e else None,mean_force=float(np.mean(f)) if f else None,
             note="historical NequIP same requested IDs, no new physics predictions")
    save(out/"result.json",dict(status="CONDITIONAL GO" if all(gate.values()) else "STOP",
             controls=summaries,comparisons=assess,gate=gate,p6_binding=msg,archived_physics=old,evaluation_wall_s=time.perf_counter()-st,gpu_h=0))
    print(json.dumps(dict(gate=gate,controls=summaries,comparisons=assess),ensure_ascii=False),flush=True)


def self_check(g,n):
    c=g["T_residual"]
    return len(c)==n and all(r["status"]=="OK" for r in c)

if __name__=="__main__":
    main()
