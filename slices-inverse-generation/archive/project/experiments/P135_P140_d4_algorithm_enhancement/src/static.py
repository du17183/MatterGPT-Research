"""Full K=8 enumeration, same-quality exact comparators, and paired decisions."""
from collections import Counter,defaultdict
from itertools import combinations
from time import perf_counter

import numpy as np

from shared import DATA,ROOT,arm,measure,take,load_gzip,dump,csv_write,emit_gzip

CHOICES=np.array(list(combinations(range(8),3)))
PAIR=np.array(list(combinations(range(3),2)))
GATE=("valid","eform_hit","gap_hit","joint")
METRICS=(*GATE,"unique_ratio","geometry","angle_geometry","nearest","cluster_coverage","fallback_rate","outlier")
STRONG={"B00":"D2","B01":"D4","B02":"ExactMaxMin","B03":"MaxSum","B04":"DPP",
        "B05":"Facility","B06":"FixedQuality","D401":"AdaptiveQuality","D402":"CoverSeparation"}


def lex(codes,*keys):
    return int(max(codes,key=lambda pos:tuple(float(k[pos]) for k in keys)+(-pos,)))


def features(p):
    rows=p["rows"]
    d=np.asarray(p["distance"],dtype=float)
    assert d.shape==(8,8) and np.isfinite(d).all() and len(rows)==8
    ranked=sorted(range(8),key=lambda j:(not rows[j]["valid"],rows[j]["score"] is None,-(rows[j]["score"] or 0),j))
    good=[j for j in ranked if rows[j]["valid"] and rows[j]["score"] is not None and rows[j]["fingerprint"]
          and rows[j]["P0_error"]<=.35]
    okfp=np.array([r["valid"] and r["fingerprint"] for r in rows])
    valid=np.sum(np.array([r["valid"] for r in rows])[CHOICES],axis=1)
    errs=np.array([r["P0_error"] if r["P0_error"] is not None and r["valid"] else 3. for r in rows])
    qmean=errs[CHOICES].mean(1)
    qmax=errs[CHOICES].max(1)
    scale=max(.01,float(d.max()))
    geom=d[CHOICES[:,PAIR[:,0]],CHOICES[:,PAIR[:,1]]]
    sep=geom.min(1)
    avg=geom.mean(1)
    if okfp.any():
        facility=(1-np.min(d[okfp][:,CHOICES],axis=-1)/scale).mean(0)
    else:
        facility=np.zeros(len(CHOICES))
    adj=np.where(okfp[None]&np.logical_not(np.eye(8,dtype=bool)),d,np.inf)
    nn=np.min(adj,axis=-1)
    nearest=np.where(np.isfinite(nn),nn/scale,0.)
    q=np.array([max(r["score"] or 0., 1e-4) for r in rows])
    G=np.exp(-2*d/scale)
    phase,basis=np.linalg.eigh(G)
    cloud=((basis*phase.clip(1e-8,None))@basis.T)*q[:,None]*q[None,:]
    dp=np.linalg.slogdet(cloud[CHOICES[:,:,None],CHOICES[:,None,:]])[1]
    if len(good)>=3:
        g=set(good)
        anchor=good[0]
        bounded=np.array([anchor in c and set(c)<=g for c in CHOICES])
    else:
        fallback=set(good+[j for j in ranked if j not in good][:3-len(good)])
        bounded=np.array([set(c)==fallback for c in CHOICES])
    base=set(ranked[:3])
    idx=int(next(i for i,c in enumerate(CHOICES) if set(c)==base))
    e0=errs[np.array(good)] if good else errs[np.array(ranked)]
    mad=float(np.median(np.abs(e0-np.median(e0))))
    feasible=lambda eps:(valid>=valid[idx])&(qmean<=qmean[idx]+eps+1e-12)&(qmax<=qmax[idx]+.05+1e-12)
    d4,trace=take(rows,d.tolist(),"D4",3,p["seed"],p["target_id"])
    d2,trace2=take(rows,d.tolist(),"D2",3,p["seed"],p["target_id"])
    def choose(m,*pref):
        return CHOICES[lex(np.flatnonzero(m),*pref)].tolist()
    u=avg/scale
    utility=.5*u+.3*facility+.2*sep/scale-.15*nearest[CHOICES].mean(1)
    pick=dict(B00=d2,B01=d4,B02=choose(bounded,sep,avg,-qmean),B03=choose(bounded,avg,sep,-qmean),
              B04=choose(bounded,dp,avg,-qmean),B05=choose(bounded,facility,avg,-qmean),
              B06=choose(feasible(.025),sep,avg,-qmean),D401=choose(feasible(min(.025,.5*mad)),sep,avg,-qmean),
              D402=choose(bounded,utility,sep,-qmean))
    if len(good)>=3:
        loose=np.array([set(c)<=set(good) for c in CHOICES])
        pick["Unanchored"]=choose(loose,sep,avg,-qmean)
    else:pick["Unanchored"]=d4
    # A retrospective label-only ceiling. Never an eligible deployable method.
    i3=np.array([len({rows[j]["e3"] for j in c if rows[j]["valid"] and rows[j]["e3"] is not None}) for c in CHOICES])
    hits=np.array([[sum(rows[j][k] for j in c) for k in GATE] for c in CHOICES])
    d4_idx=next(i for i,c in enumerate(CHOICES) if set(c)==set(d4))
    truth_feasible=(hits>=hits[d4_idx]).all(1)
    pick["E3_Oracle"]=choose(truth_feasible,i3,avg,-qmean)
    return dict(pick=pick,d=d,sep=sep,avg=avg,errors=errs,outlier=nearest,valid=valid,qmean=qmean,qmax=qmax,
                hits=hits,uniq=i3,d4_idx=d4_idx,feasible=feasible(.025),n_eligible=len(good),
                eligible=good,mad=mad,quality_fallback=sum(x["reason"]=="quality-fallback" for x in trace))


def operational(p,method,result,d=None,forced=None):
    ix=result["pick"][method] if forced is None else forced
    out=measure(p,ix,8)
    yes=result["n_eligible"]
    chosen=[p["rows"][j] for j in ix]
    return {"pool_id":p["pool_id"],"cohort":p["cohort"],"model":p["model"],"decode":p["decode"],
            "target":p["target_id"],"seed":p["seed"],"composition":p["comp_key"],"method":method,
            "n_eligible":yes,"selection_idx":ix,"selected":out["selected_ids"],
            "fallback_rate":result["quality_fallback"]/3 if method=="B01" or (method in ("B02","B03","B04","B05","D402","Unanchored") and yes<3) else 0.,
            "outlier":float(result["outlier"][ix].mean()),
            "empty_slots":0,"min_pairwise":min(result["d"][j,k] for j,k in combinations(ix,2)),
            "mean_P0_error":float(result["errors"][ix].mean()),**{k:out.get(k) for k in METRICS if k in out}}


def immutable_discovery(rows):
    return [p for p in rows if p["cohort"]=="P116/test" and p["decode"]=="C2" and p["model"]=="MLE"]


def compare(rows,left,right):
    out=defaultdict(dict)
    for r in rows:
        if r["method"] in (left,right):
            out[r["pool_id"]][r["method"]]=r
    assert all(set(x)=={left,right} for x in out.values()),(left,right)
    composition=defaultdict(list)
    for obs in out.values():
        l,r=obs[left],obs[right]
        assert l["target"]==r["target"] and l["seed"]==r["seed"]
        composition[l["composition"]].append((l,r))
    result={}
    for m in METRICS+("min_pairwise","mean_P0_error"):
        pairs=[]
        for v in composition.values():
            paired=[(l[m],r[m]) for l,r in v if l.get(m) is not None and r.get(m) is not None]
            if paired:pairs.append(np.mean(paired,axis=0))
        if not pairs:continue
        mat=np.array(pairs)
        dif=mat[:,0]-mat[:,1]
        rng=np.random.default_rng(13501)
        d=dif[rng.integers(len(dif),size=(20000,len(dif)))].mean(1)
        lo,hi,low4=np.quantile(d,[.025,.975,.0125])
        ci3=np.quantile(d,[.025/3,1-.025/3]).tolist()
        result[m]=dict(delta=float(dif.mean()),left=float(mat[:,0].mean()),right=float(mat[:,1].mean()),
            ci=[float(lo),float(hi)],three_comparison_ci=ci3,lower_simultaneous=float(low4),n=len(mat),
            win=int((dif>1e-12).sum()),tie=int((abs(dif)<=1e-12).sum()),loss=int((dif<-1e-12).sum()))
    return dict(left=left,right=right,pools=len(out),targets=len({q[left]["target"] for q in out.values()}),
                groups=len(composition),metrics=result)


def quality(c):
    return all(c["metrics"][k]["lower_simultaneous"]>=-.02-1e-12 for k in GATE)


def worthwhile(c):
    t=c["metrics"]["unique_ratio"]
    return t["delta"]>=.03-1e-12 and t["three_comparison_ci"][0]>0


def main():
    s=perf_counter()
    pools=load_gzip(DATA/"authenticated_pools.jsonl.gz")
    result=[]
    scenario=[]
    combos=[]
    for p in pools:
        t=perf_counter()
        f=features(p)
        wall=perf_counter()-t
        for method in f["pick"]:
            result.append(operational(p,method,f)|{"static_batch_time_s":wall})
        if p["fold"]=="discovery" and p["decode"]=="C2":
            d4=f["d4_idx"]
            scenario.append(dict(pool=p["pool_id"],n_eligible=f["n_eligible"],D4_indices=f["pick"]["B01"],
                exact=f["pick"]["B02"],loose=f["pick"]["Unanchored"]))
            dominated=np.zeros(len(CHOICES),bool)
            frontier=np.column_stack((f["valid"],-f["qmean"],f["sep"],f["avg"]))
            for m,x in enumerate(frontier):
                dominated[m]=((frontier>=x).all(1)&(frontier>x).any(1)).any()
            for i,c in enumerate(CHOICES):
                combos.append(dict(pool=p["pool_id"],target=p["target_id"],seed=p["seed"],combination=c.tolist(),
                    p0_mean=f["qmean"][i],p0_worst=f["qmax"][i],valid=f["valid"][i],minimum=float(f["sep"][i]),
                    average=float(f["avg"][i]),deployable_pareto=not dominated[i],fixed_quality_feasible=bool(f["feasible"][i]),
                    D4=(i==d4),E3_oracle_count=f["uniq"][i],
                    eform_hit_oracle=f["hits"][i,1],gap_hit_oracle=f["hits"][i,2],joint_oracle=f["hits"][i,3]))
    csv_write(ROOT/"P135_Quality_Diversity_Pareto.csv",combos)
    emit_gzip(DATA/"static_selected.jsonl.gz",result)
    csv_write(DATA/"static_discovery_same_anchors.csv",scenario)
    base=[r for r in result if r["cohort"]=="P116/test" and r["decode"]=="C2"]
    checks={}
    for n,main,strong in [(401,"D401",("B06","B02")),(402,"D402",("B05","B04","B03"))]:
        c=[compare(base,main,a) for a in (*strong,"B01")]
        gate1=all(worthwhile(k) for k in c[:-1])
        gate2=worthwhile(c[-1]) and quality(c[-1])
        checks[n]=dict(status="GO" if gate1 and gate2 else "CONDITIONAL GO" if gate1 else "STOP",
             primary="unique_ratio",gate1=gate1,gate2=gate2,comparisons=c,stage="P135")
        dump(arm(n)/"result.json",checks[n])
    extras=[compare(base,a,"B01") for a in ("B00","B02","B03","B04","B05","B06","Unanchored","E3_Oracle")]
    by=defaultdict(list)
    for q in result:by[q["cohort"],q["decode"],q["model"],q["seed"],q["method"]].append(q)
    csv_write(DATA/"static_by_cohort_seed.csv",
        [dict(cohort=k[0],decode=k[1],model=k[2],seed=k[3],method=k[4],n=len(z),
               **{m:float(np.mean([a[m] for a in z if a[m] is not None])) if any(a[m] is not None for a in z) else None for m in METRICS})
         for k,z in sorted(by.items())])
    dump(DATA/"static_receipt.json",dict(results=extras,primary_pools=len({x["pool_id"] for x in base}),all_pools=len(pools),
        evaluated_combinations=len(pools)*len(CHOICES),retained_primary_combo_rows=len(combos),wall_s=perf_counter()-s,gpu_h=0))
    print("EXACT",len(pools),len(combos),{k:v["status"] for k,v in checks.items()})


if __name__=="__main__":
    main()
