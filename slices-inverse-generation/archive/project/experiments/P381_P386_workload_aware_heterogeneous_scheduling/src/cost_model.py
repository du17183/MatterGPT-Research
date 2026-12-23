"""History-only CPU resource audit and grouped P96 work predictions."""
import json
import math
from collections import Counter
from pathlib import Path
from statistics import mean, median

import numpy as np

from common_s01 import OUT,EX,PROJECT,P370,P351,PR,MAN,key,input_comp,sha,read,dump,csvrows,csvwrite

X=("n","m","rank","parallel","family","tokens","n_squared","angle_proxy")
Y=("wall","target","solve","refine")


def features(row):
    w=row["raw"].split()
    start=next(i for i,k in enumerate(w) if k.isdecimal())
    degrees=Counter()
    for u,v,_ in zip(w[start::3],w[start+1::3],w[start+2::3],strict=True):
        degrees[u]+=1
        degrees[v]+=1
    return [float(row[k]) for k in X[:5]]+[len(w),row["n"]**2,sum(d*(d-1)//2 for d in degrees.values())]


def history():
    roster=read(P351/"manifests/reserved64.json")
    roster+=read(P351/"manifests/p351_run_lock.json")["roster"]
    receipt_lookup={(r["case"],r["panel"]):r for r in csvrows(P370/"P370_Ordered_FD_Results.csv") if r["arm"]=="B6"}
    seen=set()
    output=[]
    for task in roster:
        comp=input_comp(task["raw"])
        k=(task["input_sha"],task["seed"])
        if k in seen:
            continue
        seen.add(k)
        cohort="development" if task["warm"] else "independent"
        entry=receipt_lookup.get((task["case_id"],cohort))
        if entry is None:
            continue
        p=P370/entry["receipt"]
        c=read(p)
        assert key(task["raw"])==task["input_sha"]
        d=c.get("result",{}).get("diagnostics",{})
        phases=d.get("phase_seconds",{})
        opt=c.get("optimizer") or []
        fg=[x.get("stage2_wall_s",0) for x in opt]
        relax=[float(v) for k,v in phases.items() if k.startswith("relax")]
        out=task|dict(cohort=cohort,composition=comp,wall=c["wall_s"],cpu=c.get("cpu_s"),hist_status=c["status"],
            target=phases.get("get_inner_p_target"),solve=sum(fg) if fg else None,
            refine=sum(relax) if relax else None,force=c.get("force_s"),force_calls=c.get("force_calls"),
            cif_parse=d.get("cif_parse_s"),peak_kib=c.get("peak_kib"),volume_per_atom=(d.get("geometry") or {}).get("volume_per_atom_A3"),
            opt_iter=sum(o["nit"] for o in opt) if opt else None,source=str(p),
            optimize_dim=(3*(task["n"]-1)+1) if opt else None)
        out.update(zip(X,features(task)))
        output.append(out)
    return output


def regression(xx,yy,xnew,columns):
    z=xx[:,columns]
    zn=xnew[:,columns]
    mu=z.mean(axis=0)
    sd=np.maximum(z.std(axis=0),1)
    dx=np.column_stack([np.ones(len(z)),(z-mu)/sd])
    dz=np.column_stack([np.ones(len(zn)),(zn-mu)/sd])
    penalty=np.eye(dx.shape[1])*.5
    penalty[0,0]=0.
    return np.maximum(.001,np.expm1(dz@np.linalg.solve(dx.T@dx+penalty,dx.T@np.log1p(yy))))


def grouped_split(tasks):
    bench=[]
    used=set()
    old=[r for r in tasks if r["cohort"]=="independent"]
    for kind in ("fast","slow","failure"):
        cand=sorted((r for r in old if r["stratum"]==kind),key=lambda r:key("s01-dev-381:"+r["case_id"]))
        for r in cand:
            if r["composition"] in used:
                continue
            bench.append(r)
            used.add(r["composition"])
            if sum(x["stratum"]==kind for x in bench)==4:
                break
    assert len(bench)==12
    buckets={}
    for r in tasks:
        comp=r["composition"]
        n=int(key("s01-fit:"+comp)[:8],16)%100
        buckets[r["case_id"]]="benchmark" if comp in used else "train" if n<65 else "val" if n<83 else "test"
    return bench,buckets


def pairs(tasks,bucket):
    groups={str(r["composition"]) for r in tasks if bucket[r["case_id"]]=="train"}
    for name in ("val","test","benchmark"):
        assert groups.isdisjoint(r["composition"] for r in tasks if bucket[r["case_id"]]==name)


def main():
    from sklearn.ensemble import GradientBoostingRegressor
    from scipy.stats import spearmanr,pearsonr
    allr=history()
    b,splits=grouped_split(allr)
    pairs(allr,splits)
    data=np.array([[r[k] for k in X] for r in allr])
    fit=np.array([splits[r["case_id"]]=="train" for r in allr])
    out=[]
    model_for={}
    snapshots={}
    for metric in Y:
        vec=np.array([float(r[metric]) if r.get(metric) is not None else np.nan for r in allr])
        ok=fit&np.isfinite(vec)
        default_pos=max(.001,float(np.nanmedian(vec[ok]))) if ok.any() else .001
        model_for[metric]=default_pos
        p={"B0":np.full(len(allr),float(np.nanmean(vec[ok])))}
        for name,columns in (("B1",[0]),("B2",[0,1]),("B3",list(range(len(X))))):
            p[name]=regression(data[ok],vec[ok],data,columns)
        gb=GradientBoostingRegressor(n_estimators=50,max_depth=2,min_samples_leaf=4,learning_rate=.06,random_state=381)
        p["B4"]=np.maximum(.001,np.expm1(gb.fit(data[ok],np.log1p(vec[ok])).predict(data)))
        snapshots[metric]=p,vec
    phase_matrix=np.array([np.nansum([r[t] if r[t] is not None else np.nan for t in Y[1:]]) for r in allr])
    leftover=np.maximum(0.,snapshots["wall"][1]-phase_matrix)
    intercept=regression(data[fit],leftover[fit],data,[0,1])
    by={}
    for j,r in enumerate(allr):
        term={s:float(snapshots[s][0]["B2"][j]) for s in Y[1:]}
        residual=float(intercept[j])
        pred_total=float(sum(term.values())+residual)
        # Remaining changed only post GFN work. This score uses legitimately observed prefix stage time.
        if r["target"] is not None:
            ratio=min(2.,max(.5,float(r["target"])/max(.001,term["target"])))
            updated=float(r["target"]+(pred_total-term["target"])*math.sqrt(ratio))
        else:
            updated=None
        by[r["case_id"]]=dict(raw_total=float(snapshots["wall"][0]["B3"][j]),pred=pred_total,
            init=term["target"]+residual,solve=term["solve"],refine=term["refine"])
        for metric,(values,actual) in snapshots.items():
            for name,v in values.items():
                out.append(dict(case=r["case_id"],group=r["composition"],split=splits[r["case_id"]],scale=r["n"],
                    stratum=r["stratum"],stage=metric,model=name,actual=None if not np.isfinite(actual[j]) else float(actual[j]),
                    pred=float(v[j]),observable="pre_dispatch"))
            q=pred_total if metric=="wall" else term[metric]
            out.append(dict(case=r["case_id"],group=r["composition"],split=splits[r["case_id"]],scale=r["n"],
                    stratum=r["stratum"],stage=metric,model="B5",actual=None if not np.isfinite(actual[j]) else float(actual[j]),
                    pred=q,observable="pre_dispatch"))
        out.append(dict(case=r["case_id"],group=r["composition"],split=splits[r["case_id"]],scale=r["n"],
                stratum=r["stratum"],stage="wall",model="B6",actual=r["wall"],pred=updated,observable="after_target"))
    errors=[]
    for group in ("val","test","benchmark"):
        for stage in Y:
            for model in ("B0","B1","B2","B3","B4","B5","B6"):
                for bin_name in ("all","n<=8","n>8"):
                    rows=[q for q in out if q["split"]==group and q["stage"]==stage and q["model"]==model and q["pred"] is not None and q["actual"] is not None and
                            (bin_name=="all" or bin_name=="n>8" and q["scale"]>8 or bin_name=="n<=8" and q["scale"]<=8)]
                    if not rows:
                        continue
                    d=np.array([q["pred"]-q["actual"] for q in rows])
                    a=np.abs(d)
                    errors.append(dict(split=group,stage=stage,model=model,structure_size=bin_name,n=len(rows),
                        mae=a.mean(),rmse=np.sqrt(np.mean(d*d)),median_ae=np.median(a),p90=np.quantile(a,.9),
                        p95=np.quantile(a,.95),under=np.mean(d<0),over=np.mean(d>0),
                        one_sided_error_p80=np.quantile(np.maximum(-d,0),.8)))
    error_p80={t:next((float(x["one_sided_error_p80"]) for x in errors if x["split"]=="val" and x["stage"]==t and
                                    x["model"]=="B5" and x["structure_size"]=="all"),0.) for t in Y}
    batch=[]
    for r in b:
        q=by[r["case_id"]]
        batch.append(r | q | {"refinement_upper":q["refine"]+error_p80["refine"]})
    dump(MAN/"benchmark_roster.json",batch)
    dump(MAN/"cost_predictor.json",dict(b5_b2_stage=True,validation_p80=error_p80,default_phase=model_for,feature_order=X,
        receipt_input_source=str(P370/"P370_Ordered_FD_Results.csv"), groups_per_split=dict(Counter(splits.values()))))
    csvwrite(PR/"P381_Task_Manifest.csv",[r|{"split":splits[r["case_id"]]} for r in allr])
    csvwrite(PR/"P381_Stage_Cost_Profile.csv",[{k:r.get(k) for k in ("case_id","composition","cohort","stratum","n","m","rank",
        "tokens","target","solve","refine","force","force_calls","cif_parse","peak_kib","opt_iter","volume_per_atom","wall","cpu","hist_status","source")} for r in allr])
    csvwrite(PR/"P381_Resource_Requirement_Profile.csv",[dict(stage=s,threads_per_active=1,
        gpu_count=0, peak_vram_bytes=0,memory_contract="resident envelope + observed process RSS",
        max_archived_process_rss_kib=max(r["peak_kib"] or 0 for r in allr),observed_stage_peak="unrecorded") for s in Y])
    csvwrite(PR/"P381_Cost_Prediction_Results.csv",out)
    csvwrite(PR/"P381_Prediction_Error.csv",errors)
    stats=[]
    for field in (*X,"history_wall","opt_iter","force_calls","volume_per_atom","optimize_dim"):
        for stage in Y:
            pairs2=[(a[field],a[stage]) for a in allr if a.get(field) is not None and a.get(stage) is not None]
            if not pairs2 or len(pairs2)<3:
                continue
            x,y=np.asarray(pairs2).T
            stats.append(dict(feature=field,stage=stage,pairs=len(x),spearman=spearmanr(x,y).statistic if np.std(x) and np.std(y) else "",
                pearson=pearsonr(x,y).statistic if np.std(x) and np.std(y) else "", timing="diagnostic_after" if field in ("opt_iter","force_calls","volume_per_atom","optimize_dim") else "available_before"))
    csvwrite(PR/"P381_Workload_Feature_Analysis.csv",stats)
    print("history",len(allr),Counter(splits.values()),"benchmark roster",[(x["case_id"],x["stratum"],round(x["wall"],2)) for x in batch])


if __name__=="__main__":
    main()
