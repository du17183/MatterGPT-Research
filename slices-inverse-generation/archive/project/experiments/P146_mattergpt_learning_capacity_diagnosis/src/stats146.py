"""Paired composition-level inference on locked P146 data."""
from collections import Counter, defaultdict
from itertools import combinations
import json
import numpy as np
from scipy.stats import spearmanr,norm
from p146 import *

METRICS=("joint","eform_hit","gap_hit","valid","unique_ratio","geometry","joint_unique","parsed","native","relax",
         "fallback","eform_error_mean","gap_error_mean","normalized_mean_error","p0_hit")
CONTROLS=("C_MLE","T01_NCE","T01_Fixed")
ALL=("CURRENT","T0","C_MLE","C_LONG","T01_Continuous","T01_Fixed","T01_NCE","T01_MLE")

def read_rows(path):
    return list(csv_rows(path))

def numeric(v):
    return float(v) if v not in (None,"") else None

def mean(q):
    return float(np.mean(q)) if len(q) else None

def memory():
    out=SEC["B"]
    data=DATA/"memory"
    results=[]
    for p in sorted(data.glob("*_outputs.json")):
        q=read(p);b={}
        for r in q:
            r["exact_reconstruction"]=(r["first_eos"] is not None and r["token_ids"][:r["first_eos"]+1]==list(__import__("model141").sequence(r["memorized_reference"])))
            r["count_legal_slices"]=r["terminal"]=="EOS_FINISHED" and r["readout_status"]=="OK"
            r["exact_slices"]=(r["slices"].split()==r["memorized_reference"].split())
        assert len(q)>=96
        name=q[0]["policy"]
        results.append(dict(arm=name,requests=len(q),structures=len({r["target_id"] for r in q}),
             eos=sum(r["terminal"]=="EOS_FINISHED" for r in q),readout=sum(r["count_legal_slices"] for r in q),
             exact_with_EOS=sum(r["exact_reconstruction"] for r in q),exact_ordered_SLICES=sum(r["exact_slices"] for r in q),
             mean_tokens=mean([r["first_eos"]+1 if r["first_eos"] is not None else len(r["token_ids"]) for r in q])))
    if results:table(out/"memory_free_completion_results_eos_trimmed.csv",results)
    if (out/"P146B_Overfit_Results.csv").exists():return
    for n in (32,128):
        b=DATA/"training"/f"B{n}"
        if not (b/"receipt.json").exists():return
    first=[]; raw=[]; gs=[]
    for n in (32,128):
        b=DATA/"training"/f"B{n}"
        first.extend(r|{"n":n} for r in csv_rows(b/"validation.csv") if r["condition"]=="correct")
        raw.extend(r|{"n":n} for r in csv_rows(b/"validation.csv"))
        gs.extend(csv_rows(b/"conditions_gradient_by_phase.csv"))
    table(out/"P146B_Overfit_Results.csv",first);table(out/"P146B_Condition_Ablation.csv",raw)
    table(out/"gradient_by_phase_and_input.csv",gs)

def training():
    d=DATA/"training"
    table(SEC["C"]/"P146C_MLE_Learning_Curves.csv",read_rows(d/"C_MLE/validation.csv"))
    r=[];m=[]
    for b in sorted(d.glob("T01*")):
        q=read_rows(b/"validation.csv")
        r+=q
        for entry in q:
            if entry["condition"]!="correct" or entry["fold"]!="validation":continue
            seq=[json.loads(x) for x in (b/"updates.jsonl").open()][:int(entry["step"])]
            m.append(dict(arm=b.name,step=entry["step"],total_nonPAD_forward_tokens=entry["tokens_total"],
                          logical_forward=len(seq),backward=len(seq),physical_condition_views=len(seq)*(8 if b.name.endswith("single") else 24),
                          padded_token_rows=seq[-1]["padded_forward_tokens"] if seq else 0,
                          seconds=sum(x["seconds"] for x in seq),sample_exposures=len(seq)*8,
                          narrow_epochs=len(seq)*8/314))
    table(SEC["D"]/"P146D_T01_Learning_Curves.csv",r)
    table(SEC["D"]/"P146D_Conditional_Ranking_Results.csv",[q for q in r if q["condition"]=="ranking"])
    table(SEC["D"]/"P146D_Training_Budget_Comparison.csv",m)

def response():
    target_dir=DATA/"response"
    if not (target_dir/"pools.json").exists():return
    by=defaultdict(dict)
    for pool in read(target_dir/"pools.json"):
        name,mode,axis=pool["policy"].split("__")
        by[name,mode,axis][pool["target_id"]]=pool
    means=[]
    direct=[]
    for (name,mode,axis),z in sorted(by.items()):
        y=[r for p in z.values() for r in p["rows"]]
        va=[r for r in y if r["valid"]]
        m=dict(model=name,decode=mode,condition=axis,targets=len(z),requests=len(y),valid_count=len(va))
        for f in ("parsed","native","relax","valid","joint","eform_hit","gap_hit"):
            m[f+"_all"]=sum(r[f] for r in y)/len(y)
            m[f+"_among_valid"]=sum(r[f] for r in va)/len(va) if va else None
        for f in ("eform","gap","eform_error","gap_error","P0"):
            xx=[r[f] for r in va if r[f] is not None]
            m[f+"_mean"]=mean(xx);m[f+"_n"]=len(xx)
        m["unique_ratio_all"]=sum(p["pool_e3"] for p in z.values())/len(y)
        m["unique_ratio_among_valid"]=sum(p["pool_e3"] for p in z.values())/len(va) if va else None
        means.append(m)
    for name,mode in sorted({(a,b) for a,b,c in by}):
        for axis,prefix,prop,target,ref_model in (("eform","E","eform","target","P0"),("gap","G","gap","reference_gap","gap")):
            grouped={}
            groups=[]
            for k,d in by[name,mode,prefix+"_low"].items():
                hi=by[name,mode,prefix+"_high"][k]
                deltas=[]
                for r,s in zip(d["rows"],hi["rows"],strict=True):
                    if r["valid"] and s["valid"] and r[prop] is not None and s[prop] is not None:
                        deltas.append((r,s))
                groups.append((k,deltas))
                for a,b in deltas:
                    group=dict(model=name,decode=mode,axis=axis,target=k,draw=a["draw"],
                               requested_delta=b[target]-a[target],ALIGNN_delta=b[prop]-a[prop],low=a[prop],high=b[prop],
                               ref_delta=b[ref_model]-a[ref_model] if b[ref_model] is not None and a[ref_model] is not None else None,
                               gauge_equal=a["cif_sha"]==b["cif_sha"])
                    direct.append(group)
            group_count=sum(bool(q) for t,q in groups)
            obs=[r for r in direct if (r["model"],r["decode"],r["axis"])==(name,mode,axis)]
            u=np.asarray([r["requested_delta"] for r in obs]);z=np.asarray([r["ALIGNN_delta"] for r in obs])
            rr=[r for r in obs if r["ref_delta"] is not None]
            xy=[]
            # Spearman across low, central and high group-mean proxy readouts, repeated targets remain descriptive.
            for t,com in by[name,mode,"center"].items():
                for cond in (prefix+"_low","center",prefix+"_high"):
                    r=[p for p in by[name,mode,cond][t]["rows"] if p["valid"] and p[prop] is not None]
                    if r:xy.append((round(r[0][target],6),mean([p[prop] for p in r])))
            v,w=map(np.asarray,zip(*xy)) if xy else ([],[])
            groupmean=[np.mean([r["ALIGNN_delta"] for r in obs if r["target"]==t]) for t,q in groups if q]
            if group_count:
                rng=np.random.default_rng(14620261202)
                sam=np.asarray(groupmean)[rng.integers(0,group_count,(20000,group_count))].mean(1)
                lo,hi=np.quantile(sam,[.025,.975])
            else:lo=hi=None
            grouped.update(model=name,decode=mode,axis=axis,paired_both_valid=len(obs),groups_with_pairs=group_count,
                high_minus_low=mean(list(z)),composition_mean_delta=mean(groupmean),CI_low=lo,CI_high=hi,
                mean_normalized_slope=mean(list(z/u)) if len(z) else None,spearman_over_valid_target_cellmeans=
                   float(spearmanr(v,w).statistic) if len(v)>2 and np.ptp(v)>0 and np.ptp(w)>0 else None,
                independent_evaluator_proxy_delta=mean([r["ref_delta"] for r in rr]) if axis=="eform" else None,
                cross_energy_delta_correlation=float(np.corrcoef([r["ALIGNN_delta"] for r in rr],[r["ref_delta"] for r in rr])[0,1]) if axis=="eform" and len(rr)>2 and
                    np.ptp([r["ref_delta"] for r in rr])>0 and np.ptp([r["ALIGNN_delta"] for r in rr])>0 else None,
                changed_CIF=sum(not r["gauge_equal"] for r in obs))
            means.append(grouped)
    table(SEC["E"]/"P146E_C0_C2_Free_Generation.csv",means)
    table(SEC["G"]/"P146G_New_Evaluator_Cross_Check.csv",direct)

def simple_bootstrap(a,b,alpha=.05,relative=False):
    a=np.asarray(a);b=np.asarray(b)
    nz=np.isfinite(a)&np.isfinite(b)
    a=a[nz];b=b[nz]
    if not len(a):return None,None,None
    z=np.random.default_rng(14620261202).integers(0,len(a),(20000,len(a)))
    dv=(a-b)[z].mean(1); m=float((a-b).mean())
    if relative:
        k=b[z].mean(1);ok=k>0
        if not np.any(ok):return None,None,None
        dv=dv[ok]/k[ok];m/=float(b.mean())
    l,h=np.quantile(dv,[alpha/2,1-alpha/2])
    return m,float(l),float(h)

def discovery():
    d=DATA/"discovery"
    if not (d/"pools.json").exists():return
    panel=read(MAN/"discovery64.json")
    q={r["target_id"]:r for r in panel}
    families=defaultdict(dict)
    for r in read_rows(d/"per_target_metrics.csv"):
        name,mode,cond=r["arm"].split("__")
        assert mode=="C2" and cond=="center" and r["target"] in q
        families[name,r["selection"]][r["target"]]=r
    assert {a for a,s in families}==set(ALL)
    assert all(set(z)==set(q) for z in families.values())
    assert len({r["composition"] for r in q.values()})==len(q)==64
    fig=[]
    comparison=[]
    counts=[]
    for a,b in [("T01_Continuous",x) for x in ("C_MLE","T01_NCE","T01_Fixed","T01_MLE","T0","CURRENT","C_LONG")]+[("C_MLE","T0"),("C_MLE","CURRENT"),("C_LONG","C_MLE"),("C_LONG","T0")]:
        for s in ("RAW","D2","D4"):
            m,n=families[a,s],families[b,s]
            for f in METRICS:
                A=np.array([numeric(m[t][f]) if numeric(m[t][f]) is not None else np.nan for t in q])
                B=np.array([numeric(n[t][f]) if numeric(n[t][f]) is not None else np.nan for t in q])
                d1,l1,h1=simple_bootstrap(A,B)
                fam=3 if f=="joint" else 5
                _,l2,h2=simple_bootstrap(A,B,alpha=.05/fam,relative=False)
                rel,rl,rh=simple_bootstrap(A,B,relative=True)
                _,grl,grh=simple_bootstrap(A,B,alpha=.05/5,relative=True)
                dif=A-B
                ok=np.isfinite(dif)
                sd=float(np.std(dif[ok],ddof=1)) if ok.sum()>1 else None
                MDE=(norm.ppf(1-.05/(2*3))+norm.ppf(.8))*sd/np.sqrt(ok.sum()) if sd is not None else None
                rr=dict(arm=a,control=b,selection=s,metric=f,n_paired=int(ok.sum()),arm_mean=float(np.nanmean(A)),control_mean=float(np.nanmean(B)),
                        delta=d1,CI95_low=l1,CI95_high=h1,family_CI_low=l2,family_CI_high=h2,relative=rel,relative_CI_low=rl,relative_CI_high=rh,
                        geometry_guard_simultaneous_lo=grl,geometry_guard_simultaneous_hi=grh,paired_sd=sd,design_MDE80=MDE,
                        win=int((dif>1e-12).sum()),tie=int((abs(dif)<=1e-12).sum()),loss=int((dif< -1e-12).sum()),
                        paired_sampling_seed=f"{m[next(iter(q))]['seed']}",update_seed_model=a not in ("T0","CURRENT") and 14142 or "",
                        update_seed_baseline=b not in ("T0","CURRENT") and 14142 or "")
                comparison.append(rr)
                if s=="D4" and f in METRICS[:7]:
                    for difficulty in sorted({r["difficulty"] for r in q.values()}):
                        indices=[i for i,k in enumerate(q) if q[k]["difficulty"]==difficulty]
                        v,ll,hh=simple_bootstrap(A[indices],B[indices])
                        fig.append(dict(arm=a,control=b,difficulty=difficulty,metric=f,groups=len(indices),delta=v,lo=ll,hi=hh))
    totals=read_rows(d/"all_arm_summary.csv")
    for x in totals:
        x["arm"]=x["arm"].split("__")[0]
        x["train_seed"]=14142 if x["arm"] not in ("T0","CURRENT") else "42_native" if x["arm"]=="T0" else 9301
    output=SEC["F"]
    table(output/"P146F_Paired_Metrics.csv",comparison)
    table(output/"P146F_All_Generation_Results.csv",totals)
    table(output/"P146F_Difficulty_Strata_Analysis.csv",fig)
    table(ROOT/"P146_Final_System_Comparison.csv",totals)
    table(SEC["D"]/"P146D_Final_System_Results.csv",[r for r in totals if r["selection"] in ("D2","D4")])
    table(SEC["D"]/"P146D_Free_Generation_Results.csv",[r|{"panel":"discovery64"} for r in totals]+
          [r|{"panel":"validation12"} for r in csv_rows(DATA/"validation/all_arm_summary.csv")])
    z={r["control"]:r for r in comparison if r["arm"]=="T01_Continuous" and r["selection"]=="D4" and r["metric"]=="joint"}
    delivery=dict(primary_pass=all(z[x]["family_CI_low"]>0 for x in CONTROLS) and z["C_MLE"]["delta"]>=.03,
                  guard_pass=all(r["family_CI_low"]>=-.02 for r in comparison if r["control"]=="C_MLE" and r["arm"]=="T01_Continuous"
                        and r["selection"]=="D4" and r["metric"] in ("valid","eform_hit","gap_hit","unique_ratio")),
                  geometry_guard_pass=next(r["geometry_guard_simultaneous_lo"]>=-.05 for r in comparison if r["control"]=="C_MLE" and
                   r["arm"]=="T01_Continuous" and r["selection"]=="D4" and r["metric"]=="geometry"),
                  primary=z,configs=read(MAN/"selection_before_discovery.json")["selected"],N_train_seeds=1)
    save(SEC["H"]/"predefined_gates.json",delivery)

if __name__=="__main__":
    import sys
    for name in sys.argv[1:]:
        locals()[name]()
