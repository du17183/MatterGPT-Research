"""Read the actual numeric receipts, strict endpoints and paired timing uncertainty."""
from collections import defaultdict
from pathlib import Path
from statistics import median
import numpy as np

from p400_common import OUT,csvrows,key,put,read,sha,table

A=OUT/"P396_objective_budget_semantics"
B=OUT/"P397_ordered_batch_fair_comparison"
BRANCH="native_ordered"


def solver(rec):
    return rec.get("optimizer",[])


def same_geometry(x,y):
    from pymatgen.core import Structure
    from reference65 import matcher, pair
    a,b=(r.get("cif") if r["status"]=="UNIQUE_CIF" else None for r in (x,y))
    if not a or not b:return dict(both_cif=False,bytes=None,match=None,normalized_rms=None,max_displacement_A=None,volume_delta=None)
    assert sha(a)==x["cif_sha"] and sha(b)==y["cif_sha"]
    if x["cif_sha"]==y["cif_sha"]:
        return dict(both_cif=True,bytes=True,match=True,normalized_rms=0.,max_displacement_A=0.,volume_delta=0.)
    u,v=Structure.from_file(a),Structure.from_file(b)
    m=matcher()
    equal,one=pair(m,u,v)
    r=m.get_rms_dist(u,v)
    return dict(both_cif=True,bytes=False,match=equal,one_way=one,normalized_rms=float(r[0]) if r else None,
        max_displacement_A=None,normalized_max=float(r[1]) if r else None,volume_delta=(v.volume/u.volume-1),
        normalized_units="average free length per atom; see pymatgen StructureMatcher")


def force(r):
    return (r.get("native_forces") or {}).get("last_force_norm")


def trial(rec):
    o=solver(rec)
    return (rec["status"],rec.get("cif_sha"),rec.get("native_forces"),rec.get("result",{}).get("graph_cert_sha256"),
            [tuple(w.get(k) for k in ("x0_sha","x_end_sha","gradient_sha","target_sha","bounds_sha",
                                     "physical_scalar_evaluations","nit","task","trace_sha")) for w in o])


def reduction(ref,test):
    a=np.array(ref,dtype=float); b=np.array(test,dtype=float)
    rng=np.random.default_rng(397400)
    x=rng.integers(0,len(a),(20000,len(a)))
    t=1-b[x].sum(1)/a[x].sum(1)
    ci=np.quantile(t,[.025,.975])
    return 1-b.sum()/a.sum(),float(ci[0]),float(ci[1])


def fields(r):
    arr=solver(r)
    gradient_time=[a["median_fg_s"] for a in arr if a["median_fg_s"] is not None]
    return dict(status=r["status"], p96_s=r["wall_s"], process_cpu_s=r.get("cpu_s"),
        rss_upper_kib=r.get("peak_kib"),stage2_s=sum(v["stage2_wall_s"] for v in arr) if arr else None,
        physical=sum(a["physical_scalar_evaluations"] for a in arr),gradient_requests=sum(a["gradient_requests"] for a in arr),
        batch_invocations=sum(a["batch_invocations"] for a in arr),
        projected_grad=arr[-1]["projected_grad"] if arr else None,
        gradient_median_s=median(gradient_time) if gradient_time else None,
        probe_peak_bytes=max((a["working_array_estimated_bytes"] for a in arr if a["working_array_estimated_bytes"]),default=None),
        optimizer_nfev=sum(a["optimizer_nfev"] for a in arr),cif_sha=r.get("cif_sha"),last_force=force(r),
        has_optimizer=bool(arr),physical_budget=sum(a["physical_budget"] for a in arr))


def main():
    name=read(OUT/"manifests/limit_jobs.json")[0]["id"]
    ref=[("legacy_native","legacy_ordered"),("native_serial","native_ordered"),
         ("hard_serial","hard_ordered"),("cap_serial","cap_ordered")]
    p=OUT/"raw/p396"/key(name)
    comparison=[]
    for a,b in ref:
        x,y=(read(p/arm/"receipt.json") for arm in (a,b))
        comparison.append(dict(mode="P396",case=name,reference=a,method=b,force_d01=force(x),force_b=force(y),
                               **same_geometry(x,y)))
    table(A/"P396_Geometry_Consistency.csv",comparison)
    each=[];stats=[];geo=list(comparison);strict={}
    for name,manifest in (("p397","p397_jobs"),("p397_historical64","p397_historical64"),("p397_holdout","b_new_holdout"),("p397_lean","b_new_holdout")):
        base=OUT/"raw"/name
        if not (base/"batch.json").is_file():continue
        tape=read(OUT/"manifests"/f"{manifest}.json")
        cells=defaultdict(dict)
        vals=defaultdict(list)
        for job in tape:
            d=base/key(job["id"])
            given={a.name:read(a/"receipt.json") for a in d.iterdir()}
            target={}
            for arm,r in sorted(given.items()):
                refarm="legacy_native" if name=="p397_lean" else "native_serial" if arm.startswith("native_") else "hard_serial"
                vs=given[refarm]
                numeric=trial(r)==trial(vs)
                record=dict(campaign=name,case=job["id"],arm=arm,reference=refarm,exact_trace_and_end=numeric,**fields(r))
                each.append(record);target[arm]=record;vals[arm].append(numeric)
                if arm!=refarm:
                    g=same_geometry(vs,r)
                    geo.append(dict(mode=name,case=job["id"],reference=refarm,method=arm,force_d01=force(vs),force_b=force(r),
                               **g))
            cells[job["id"]]=target
        strict[name]={arm:dict(n=len(v),exact=sum(v)) for arm,v in vals.items()}
        is_arm=set.intersection(*(set(x) for x in cells.values()))
        comp=[]
        for arm in sorted(is_arm):
            stem="legacy_native" if name=="p397_lean" else "hard_serial" if arm.startswith("hard_") else "native_serial"
            if arm!=stem:comp.append((stem,arm))
        if BRANCH in is_arm:
            comp.extend((k,BRANCH) for k in ("native_reverse","native_numpy") if k in is_arm)
        for a,b in comp:
            for field in ("p96_s","stage2_s","gradient_median_s"):
                xy=[(r[a][field],r[b][field]) for r in cells.values() if r[a][field] is not None and r[b][field] is not None]
                if not xy:continue
                pp,lo,hi=reduction(*zip(*xy))
                stats.append(dict(scope=name,reference=a,candidate=b,metric=field,effect=pp,lo95=lo,hi95=hi,n=len(xy),
                                  sign="positive = lower time",boot_n=20000,seed=397400))
    for f in ("Strong_Baseline_Comparison","Runtime_Results","Physical_Evaluation_Count","Gradient_Accuracy"):
        table(B/f"P397_{f}.csv",each)
    table(B/"P397_Geometry_Results.csv",geo)
    table(B/"P397_Paired_Effects.csv",stats)
    if not (B/"gate_inputs.json").exists():
        put(B/"gate_inputs.json",strict)
    print("Paired geometry",len(geo),"timing cells",len(each),strict,flush=True)


if __name__=="__main__":
    main()
