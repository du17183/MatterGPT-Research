"""Paired target-level statistics and all-request funnel accounting."""
from collections import Counter,defaultdict
from functools import lru_cache
from itertools import combinations
from math import gcd
from time import perf_counter
import json
import numpy as np
from data189 import write_csv,dump,sha
from prepare200 import D,OLD,R,read
from select111 import measure,take

P200=R/"P200_composition_topology_factorial"
P201=R/"P201_property_response"
P205=R/"P205_final_decision"


def lines(path):
    with path.open() as f:
        return list(map(json.loads,f))


def composition_key(atoms,reduced=False):
    counts=Counter(atoms)
    g=gcd(*counts.values()) if reduced and counts else 1
    return tuple(sorted((a,n//g) for a,n in counts.items()))


def entropy(counts):
    total=sum(counts)
    return float(-sum(k/total*np.log2(k/total) for k in counts if k)) if total else 0.


def stats(x):
    v=np.array([i for i in x if i is not None],dtype=float)
    n=len(v)
    if n==0:
        return dict(mean=None,lo=None,hi=None,n=0)
    if n==1:
        return dict(mean=float(v[0]),lo=None,hi=None,n=n)
    if not np.isfinite(v).all():
        raise ValueError("Nonfinite metric")
    rng=np.random.default_rng(200205)
    b=v[rng.integers(0,n,size=(20000,n))].mean(1)
    lo,hi=np.quantile(b,[.025,.975])
    return dict(mean=float(v.mean()),lo=float(lo),hi=float(hi),n=n)


def select_cluster(pool,idx):
    rep=[]
    seen=set()
    for i in idx:
        r=pool["rows"][i]
        if r["valid"] and r["fingerprint"] and r["e3"] not in seen:
            rep.append(i);seen.add(r["e3"])
    cell=pool["rows"]
    d=pool["distance"]
    values=[d[i][j] for i,j in combinations(rep,2) if cell[i]["composition"]==cell[j]["composition"]]
    return dict(within_composition_distance=float(np.mean(values)) if values else None,
                within_composition_pairs=len(values))


def collect(tag):
    root=D/tag
    model=lines(root/"raw.jsonl")
    endpoint=read(root/"evaluation/work/endpoint_records.json")
    assert {v["row_id"] for v in endpoint}=={v["row_id"] for v in model}
    index={r["row_id"]:r for r in endpoint}
    by_stage=defaultdict(list)
    for v in endpoint:
        by_stage[v["target_id"]].append(v)
    pools=read(root/"pools.json")
    geo=read(root/"evaluation/work/geometry_receipt.json")
    sec=read(root/"metric_receipt.json")["seconds"]
    evals={}
    for k in ("p0","alignn"):
        h=root/"evaluation/work"/k
        rr=read(h/"receipt.json")
        times={r["structure_sha256"]:r["eval_wall_s"] for r in lines(h/"predictions.jsonl")}
        evals[k]=(rr,times)
    chosen=[];groups=[];cost=[]
    arms=defaultdict(lambda:dict(gen_s=0.,comp_s=0.,topology_calls=0,comp_calls=0,calls_native=0,
                                   eval_times=defaultdict(float),n=0,topology_receipt_s=0.,selected=Counter(),
                                   selector_s=defaultdict(float),reconstruction_worker_s=0.))
    for p in pools:
        members=sorted(by_stage[p["target_id"]],key=lambda v:v["draw_index"])
        assert [v["row_id"] for v in members]==[v["id"] for v in p["rows"]] and len(members)==8
        first=members[0]
        arm=first["arm"]; tar=first["comp_group"]; scope=first["case"]
        g=arms[arm]
        g["n"]+=len(members)
        g["gen_s"]+=sum(r["completion_s"] for r in members)
        g["comp_s"]+=sum(r["composition_share_s"] for r in members)
        g["topology_calls"]+=first["forward_calls"] if arm!="N0" else 0
        g["comp_calls"]+=first["physical_comp_forwards"]
        g["calls_native"]+=first["forward_calls"] if arm=="N0" else 0
        g["reconstruction_worker_s"]+=sum(r["geometry"]["wall_s"] for r in members)
        for v in members:
            if v["geometry"]["valid"]:
                for name,(_,tt) in evals.items():
                    g["eval_times"][name]+=tt[v["geometry"]["structure_sha256"]]
        for mode in ("RAW","D2","D4"):
            start=perf_counter()
            if mode=="RAW":
                idx=list(range(8));audit=[]
            else:
                idx,audit=take(p["rows"],p["distance"],mode,3,p["seed"],p["target_id"])
            g["selector_s"][mode]+=perf_counter()-start
            selected=[p["rows"][j] for j in idx]
            first_rows=[members[j] for j in idx]
            val=measure(p,idx,8)
            qualified=len({v["e3"] for v in selected if v["valid"] and v["joint"]})
            g["selected"][mode]+=qualified
            c_all={label:Counter(composition_key(v["atom_symbols"],reduced=red) for v in first_rows if v["atom_symbols"])
                  for label,red in (("absolute",False),("reduced",True))}
            elements=set(w for v in first_rows for w in v["atom_symbols"])
            items={k:val[k] for k in ("valid","native","parsed","relax","eform_hit","gap_hit","joint","unique_ratio",
                       "eform_mae","gap_mae","joint_hit_if_valid","eform_hit_if_valid","gap_hit_if_valid")}
            groups.append(dict(target=tar,arm=arm,scope=scope,support=first["support"],
                mode=mode,**items,**select_cluster(p,idx),axis=first["axis"],output=len(idx),input=8,
                reasonable=round(items["valid"]*len(idx)),unique=val["e3_unique"],qualified_unique=qualified,
                q_rate=qualified/len(idx),valid_composition=sum(v["comp_status"]=="VALID" for v in first_rows)/len(idx),
                accepted_graph=sum(v["status"]=="ACCEPTED" for v in first_rows)/len(idx),
                unique_composition=len(c_all["absolute"])/len(idx),
                unique_reduced=len(c_all["reduced"])/len(idx),
                composition_entropy=entropy(c_all["absolute"].values()),
                elements=len(elements),atoms_mean=np.mean([len(v["atom_symbols"]) for v in first_rows]),
                property_p0_mae=float(np.mean([q["P0_error"] for q in selected if q["P0_error"] is not None]))
                   if any(q["P0_error"] is not None for q in selected) else None))
            for j,item in zip(idx,selected,strict=True):
                raw=members[j]
                chosen.append(dict(target=tar,arm=arm,case=scope,mode=mode,draw=raw["draw_index"],row_id=raw["row_id"],
                    comp_status=raw["comp_status"],structure_status=raw["geometry"]["status"],CIF=item["cif"],
                    valid=item["valid"],eform=item["eform"],gap=item["gap"],P0=item["P0"],eform_hit=item["eform_hit"],
                    gap_hit=item["gap_hit"],joint=item["joint"],e3=item["e3"],audit=audit))
    for arm,g in sorted(arms.items()):
        geometry=geo["arm_wall"]["B:"+arm]["wall_s"]
        generation=g["gen_s"]; composition=g["comp_s"] if arm!="N0" else None
        topology=generation-composition if composition is not None else None
        pc={}
        for k,value in g["eval_times"].items():
            rr,tt=evals[k]
            pc[k]=rr["wall_s"]*value/max(sum(tt.values()),1e-12)
        for mode in ("RAW","D2","D4"):
            wall=generation+geometry+sum(pc.values())+sec*g["n"]/len(endpoint)+g["selector_s"][mode]
            count=g["selected"][mode]
            cost.append(dict(arm=arm,mode=mode,input_requests=g["n"],composition_s=composition,topology_s=topology,
                native_joint_generation_s=generation if arm=="N0" else None,full_generation_s=generation,
                geometry_wall_s=geometry,geometry_worker_s=g["reconstruction_worker_s"],geometry_startup_s=geo["warm_s"],
                property_p0_allocated_s=pc.get("p0",0),alignn_allocated_s=pc.get("alignn",0),
                dedup_allocated_s=sec*g["n"]/len(endpoint),selector_s=g["selector_s"][mode],total_wall_est_s=wall,
                topology_batch_forwards=g["topology_calls"],composition_batch_forwards=g["comp_calls"],
                joint_ar_batch_forwards=g["calls_native"],qualified_unique=count,qualified_unique_per_min_est=60*count/wall,
                seconds_per_qualified_unique=wall/count if count else None))
    base=root
    dump(base/"group_metrics.json",groups)
    dump(base/"selection_ledger.json",chosen)
    dump(base/"arm_costs.json",cost)
    return groups,chosen,cost


FEATURES=("valid_composition","accepted_graph","parsed","valid","unique_ratio","eform_hit","gap_hit","joint",
          "q_rate","joint_hit_if_valid","eform_mae","gap_mae","property_p0_mae","within_composition_distance",
          "unique_composition","unique_reduced","composition_entropy","elements","atoms_mean")


def summarize(groups):
    bins=defaultdict(list)
    for r in groups:
        bins[r["arm"],r["mode"]].append(r)
    out=[]
    for (arm,mode),rr in sorted(bins.items()):
        x=dict(arm=arm,mode=mode,targets=len(rr),input=sum(r["input"] for r in rr),
               output=sum(r["output"] for r in rr),qualified_unique=sum(r["qualified_unique"] for r in rr))
        for k in FEATURES:
            q=stats([r[k] for r in rr])
            x.update({k:q["mean"],k+"_lo":q["lo"],k+"_hi":q["hi"],k+"_n":q["n"]})
        out.append(x)
    return out


CONTRASTS={
 "native_gain":dict(N1=1,N0=-1),
 "canonical_diag":dict(X11=1,X00=-1),
 "composition_given_TM":dict(X10=1,X00=-1),
 "composition_given_TD":dict(X11=1,X01=-1),
 "topology_given_CM":dict(X01=1,X00=-1),
 "topology_given_CD":dict(X11=1,X10=-1),
 "composition_main":dict(X10=.5,X11=.5,X00=-.5,X01=-.5),
 "topology_main":dict(X01=.5,X11=.5,X00=-.5,X10=-.5),
 "interaction":dict(X11=1,X10=-1,X01=-1,X00=1),
 "canonical_transport":dict(X11=1,X00=-1,N1=-1,N0=1)
}


def contrast(groups,cfg,mode,metric):
    d=defaultdict(dict)
    for r in groups:
        if r["mode"]==mode and r["arm"] in cfg:
            d[r["target"]][r["arm"]]=r[metric]
    keep=[]
    for _,x in sorted(d.items()):
        assert x.keys()==cfg.keys()
        if all(k is not None for k in x.values()):
            keep.append(sum(x[k]*f for k,f in cfg.items()))
    return keep


def sign_flip(v):
    if not len(v):
        return None
    v=np.array(v,dtype=float)
    g=np.random.default_rng(200205)
    x=(g.integers(0,2,(50000,len(v)))*2-1)*v
    return float((1+(np.abs(x.mean(1))>=abs(v.mean())-1e-12).sum())/50001)


def holm(p):
    m=0
    out={}
    for i,(k,v) in enumerate(sorted(p.items(),key=lambda item:item[1])):
        m=max(m,v*(len(p)-i))
        out[k]=min(1.,m)
    return out


def factorial():
    groups,chosen,cost=collect("p200_factorial")
    out=[]
    for name,config in CONTRASTS.items():
        for mode in ("RAW","D2","D4"):
            for f in FEATURES:
                v=contrast(groups,config,mode,f)
                q=stats(v)
                p=sign_flip(v) if mode=="RAW" and f=="q_rate" else None
                out.append(dict(contrast=name,mode=mode,metric=f,**q,p_sign_flip=p,
                    win=sum(i>1e-10 for i in v),tie=sum(abs(i)<=1e-10 for i in v),loss=sum(i< -1e-10 for i in v)))
    core={r["contrast"]:r for r in out if r["mode"]=="RAW" and r["metric"]=="q_rate"}
    family=holm({n:core[n]["p_sign_flip"] for n in ("composition_main","topology_main","interaction")})
    for k,v in family.items():
        core[k]["p_holm"]=v
    write_csv(P200/"P200_Factorial_Experiment.csv",groups)
    write_csv(P200/"P200_Contrast_Effects.csv",out)
    write_csv(P200/"P200_Compute_Cost.csv",cost)
    write_csv(P205/"P205_Composition_Topology_Factorial.csv",summarize(groups))
    result={k:core[k] for k in core}
    x=result["canonical_transport"]
    reversal=result["native_gain"]["mean"]>0 and result["canonical_diag"]["mean"]<0
    shift=bool(reversal or (abs(x["mean"])>.03 and (x["lo"]>0 or x["hi"]<0)))
    replicated=result["native_gain"]["lo"]>0
    cm=result["composition_main"]
    tm=result["topology_main"]
    passed=(replicated and not shift and cm["mean"]>=.03 and cm["lo"]>0 and cm["p_holm"]<=.05
            and result["composition_given_TM"]["mean"]>=0 and result["composition_given_TD"]["mean"]>=0)
    dump(D/"P200_decision.json",dict(core=result,independent_native_replicated=replicated,
          materially_transport_conflicted=shift,P202_release=passed,
          topology_effect_supported=tm["lo"]>0 and tm["p_holm"]<=.05,
          source_csv_sha=sha(P200/"P200_Contrast_Effects.csv")))


def f_comp(proposals):
    """Train-only attribute predictor for diagnosing changes in proposed chemistry."""
    from conditional import PMD
    from sklearn.preprocessing import PolynomialFeatures
    from sklearn.linear_model import Ridge
    specs=read(PMD/"domain.json")
    symbols=specs["elements"]
    lookup={a:i+1 for i,a in enumerate(symbols)}
    a=np.load(PMD/"channels.npz")["atoms"]
    label=np.load(OLD/"data/labels.npz")
    y=label["y"]
    train,val=label["Train"],label["Validation"]
    K=len(symbols)+1
    def X(aa):
        n=np.count_nonzero(aa,axis=1)
        count=np.stack([np.bincount(c[c>0],minlength=K) for c in aa])
        return np.c_[count[:,1:]/n[:,None].clip(1),n]
    fn=PolynomialFeatures(2,include_bias=False)
    z=X(a)
    it=fn.fit_transform(z[train])
    m=Ridge(alpha=4.,solver="cholesky").fit(it,y[train])
    pv=m.predict(fn.transform(z[val]))
    exact={composition_key([symbols[int(w)-1] for w in a[j] if w],True) for j in train}
    gg=np.zeros((len(proposals),20),dtype=int)
    for j,q in enumerate(proposals):
        atoms=q["canonical_atoms"]
        gg[j,:len(atoms)]=[lookup[w] for w in atoms]
        q["present_in_train_reduced_formula"]=composition_key(atoms,True) in exact
    pp=m.predict(fn.transform(X(gg)))
    for v,k in zip(proposals,pp,strict=True):
        v["comp_prediction_E"]=float(k[0]) if v["comp_status"]=="VALID" else None
        v["comp_prediction_B"]=float(k[1]) if v["comp_status"]=="VALID" else None
    return dict(fit="P196 Train-only quadratic ridge on fractions + N, alpha 4",
        val_n=len(val),val_MAE=np.abs(pv-y[val]).mean(0).tolist(),
        val_R2=(1-((pv-y[val])**2).mean(0)/y[val].var(0)).tolist(),
        warnings="Descriptive proposal-only diagnostic, no CIF or inference label, no confidence model")


def response():
    groups,chosen,cost=collect("p201_response")
    props=lines(D/"p201_response/proposals.jsonl")
    cached=D/"composition_predictions.json"
    if cached.is_file():
        checkpoint=read(cached)
        assert checkpoint["source_sha"]["p201_response"]==sha(D/"p201_response/proposals.jsonl")
        cache={(a["target_id"],a["policy"],a["draw_index"]):a for a in checkpoint["values"]["p201_response"]}
        for q in props:
            q.update(cache[(q["target_id"],q["policy"],q["draw_index"])])
        fit=checkpoint["fit"]
    else:
        fit=f_comp(props)
    panels=read(D/"targets.json")["response"]
    roster={r["id"]:r for r in panels}
    agg=defaultdict(dict)
    M=defaultdict(dict)
    dump(P201/"p201_proxy_fit_receipt.json",fit)
    for a in props:
        agg[(a["target_id"],a["policy"])][a["draw_index"]]=a
    for q in chosen:
        if q["mode"]=="RAW":
            M[q["target"],q["arm"]][q["draw"]]=q
    data=[]
    axes=("energy","gap","joint","rng_only","shuffle","mean","no_target")
    elems=[]
    for (target,arm),p in sorted(agg.items()):
        assert set(p)==set(range(8))
        counts=Counter(w for v in p.values() for w in v["canonical_atoms"])
        elems.extend(dict(target=target,arm=arm,element=w,count=count,
                          frequency=count/sum(counts.values())) for w,count in sorted(counts.items()))
        if arm=="correct":
            continue
        B=agg[target,"correct"]
        diffs=[]
        base_counts=Counter(w for v in B.values() for w in v["canonical_atoms"])
        tv=.5*sum(abs(counts[w]/max(1,sum(counts.values()))-base_counts[w]/max(1,sum(base_counts.values())))
                  for w in counts.keys()|base_counts.keys())
        for j,q in p.items():
            b=B[j]
            Y=M[target,arm][j]
            Y0=M[target,"correct"][j]
            r0=roster[target]
            source=q["composition_target"]
            dc=[]
            for f in ("comp_prediction_E","comp_prediction_B"):
                dc.append(q[f]-b[f] if q[f] is not None and b[f] is not None else None)
            est=[]
            for f in ("eform","gap"):
                est.append(Y[f]-Y0[f] if Y[f] is not None and Y0[f] is not None else None)
            diffs.append(dict(target=target,arm=arm,case=r0["cohort"],base_support=r0["support"]["category"],
                intervention_support=q["intervention_support"],draw=j,target_E=r0["e"],target_B=r0["b"],
                proposed_target_E=source[0],proposed_target_B=source[1],
                E_requested_shift=source[0]-r0["e"],B_requested_shift=source[1]-r0["b"],
                composition_changed=composition_key(q["canonical_atoms"])!=composition_key(b["canonical_atoms"]),
                reduced_formula_changed=composition_key(q["canonical_atoms"],True)!=composition_key(b["canonical_atoms"],True),
                n_atoms_delta=len(q["canonical_atoms"])-len(b["canonical_atoms"]),
                n_elements_delta=len(set(q["canonical_atoms"]))-len(set(b["canonical_atoms"])),
                composition_distribution_TV=tv,
                comp_pred_E_delta=dc[0],comp_pred_B_delta=dc[1],CIF_E_delta=est[0],CIF_B_delta=est[1],
                E_own_slope=est[0]/(source[0]-r0["e"]) if arm in ("energy","joint") and est[0] is not None else None,
                B_own_slope=est[1]/(source[1]-r0["b"]) if arm in ("gap","joint") and est[1] is not None else None,
                E_cross_slope=est[0]/(source[1]-r0["b"]) if arm=="gap" and est[0] is not None else None,
                B_cross_slope=est[1]/(source[0]-r0["e"]) if arm=="energy" and est[1] is not None else None,
                eform_error=abs(Y["eform"]-r0["e"]) if Y["eform"] is not None else None,
                gap_error=abs(Y["gap"]-r0["b"]) if Y["gap"] is not None else None,
                original_valid=Y0["valid"],intervention_valid=Y["valid"],
                train_seen_reduced=q["present_in_train_reduced_formula"]))
        data.extend(diffs)
    write_csv(P201/"P201_Target_Intervention.csv",data)
    write_csv(P201/"P201_Elements_By_Target.csv",elems)
    write_csv(P201/"P201_Target_Shuffle_Results.csv",[r for r in groups if r["arm"] in {"correct","shuffle","mean","no_target"}])
    write_csv(P201/"P201_Compute_Cost.csv",cost)
    groupwise=[]
    control_effects=[]
    keys=("composition_changed","reduced_formula_changed","n_atoms_delta","n_elements_delta","composition_distribution_TV",
          "comp_pred_E_delta","comp_pred_B_delta","CIF_E_delta","CIF_B_delta","E_own_slope","B_own_slope",
          "E_cross_slope","B_cross_slope","train_seen_reduced")
    for case in ("Validation","Calibration","ALL"):
        for arm in axes:
            selected=[q for q in data if q["arm"]==arm and (q["case"]==case or case=="ALL")]
            by=defaultdict(list)
            for q in selected:
                by[q["target"]].append(q)
            for k in keys:
                means=[]
                for vv in by.values():
                    vv=[q[k] for q in vv if q[k] is not None]
                    if vv:
                        means.append(float(np.mean(vv)))
                x=stats(means)
                groupwise.append(dict(case=case,arm=arm,metric=k,**x,paired_draws=sum(q[k] is not None for q in selected)))
            for k in FEATURES:
                control={q["target"]:q[k] for q in groups if q["mode"]=="RAW" and q["arm"]=="correct"}
                index={q["target"]:q[k] for q in groups if q["mode"]=="RAW" and q["arm"]==arm and q["target"] in by}
                diffs=[v-control[t] for t,v in sorted(index.items()) if v is not None and control[t] is not None]
                control_effects.append(dict(case=case,arm=arm,metric=k,**stats(diffs)))
    write_csv(P201/"P201_Composition_Response.csv",groupwise)
    write_csv(P201/"P201_Control_Contrasts.csv",control_effects)
    write_csv(P205/"P205_Composition_Diversity.csv",
              [r for r in summarize(groups) if r["mode"]=="RAW"])
    write_csv(P205/"P205_Property_Hit_Results.csv",groups)
    dump(D/"P201_stats_ready.json",dict(targets=len(panels),model_requests=len(props),
        shift_rows=len(data),inference_groups=len(groups),proxy_fit=fit))


if __name__=="__main__":
    import sys
    {"factorial":factorial,"response":response}[sys.argv[1]]()
