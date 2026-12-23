"""Risk, prefix observability, and offline cost budgets on frozen endpoint ledgers."""
import warnings
from scipy.stats import beta
from sklearn.metrics import roc_auc_score,average_precision_score
from sklearn.neural_network import MLPClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from common121 import *

def read_amfr():
    m={r["id"]:r for r in jsonlines(AMFR/"profiling/cohort.jsonl")}
    st={r["id"]:r for r in jsonlines(AMFR/"profiling/full_stage12.jsonl")}
    rec=jsonlines(AMFR/"profiling/full_det_stage3.jsonl")
    assert len(rec)==len(m)==len(st)==500 and set(m)==set(st)=={r["id"] for r in rec}
    out=[]
    for r in rec:
        rid=r["id"]; src=m[rid]; full=r["arms"].get("B0") or {}; short=r["arms"].get("B1") or {}; old=r["arms"].get("B3") or {}
        geo=r.get("geometry") or {}; initial=r.get("initial") or {}
        g=parse(src["SLICES"])
        c=composition(g)
        t=st[rid]["timings"] if "timings" in st[rid] else {}
        y=bool(short.get("qualified"))
        y2=bool(short.get("match"))
        x=np.r_[feat(g),np.array([geo.get(k,np.nan) for k in ("min_distance","volume_per_atom","condition","covalent_ratio")]),
                   np.array([initial.get(k,np.nan) for k in ("max_force","max_abs_stress","energy_eV_atom")])]
        out.append(dict(id=rid,c=c,fold=fold(c),x=x,available=bool(np.isfinite(x).all() and short and full),
                   early_ok=y,early_match=y2,full_ok=bool(full.get("qualified")),full_match=bool(full.get("match")),
                   old_ok=bool(old.get("qualified")),old_match=bool(old.get("match")),old_route=old.get("route"),
                   t12=st[rid].get("wall_seconds",0.), tfull=full.get("routing_compute_seconds",0.),
                   tshort=short.get("routing_compute_seconds",0.), told=old.get("routing_compute_seconds",0.)))
    assert sum(r["full_ok"] for r in out if m[r["id"]]["split"]=="val")==390
    return out

def fit_scores(all_,models):
    good=[r for r in all_ if r["available"] and r["fold"]=="train"]
    y=[int(r["early_ok"]) for r in good]
    for _,model in models.items():
        with warnings.catch_warnings():
            warnings.simplefilter("ignore",category=UserWarning)
            model.fit([r["x"] for r in good],y)
    return {name:{r["id"]:float(model.predict_proba([r["x"]])[0,0]) if r["available"] else 1.1 for r in all_}
            for name,model in models.items()}

def cpupper(fail,n,tail):
    return float(beta.ppf(1-tail,fail+1,n-fail)) if 0<=fail<n else 1.

def metrics(scope,accepted,mode="bypass"):
    n=len(scope)
    bad=sum(not r["early_ok"] for r in accepted)
    ids={r["id"] for r in accepted}
    if mode=="fallback":
        # Run short, retain successful outputs, call full if a short trial fails its guard.
        yes=[]; matched=[]; t=[]
        for r in scope:
            use=r["id"] in ids
            success=use and r["early_ok"]
            yes.append(success or r["full_ok"])
            matched.append(r["early_match"] if success else r["full_match"])
            t.append(r["t12"]+(r["tshort"] if use else 0)+(r["tfull"] if not success else 0))
    else:
        yes=[r["early_ok"] if r["id"] in ids else r["full_ok"] for r in scope]
        matched=[r["early_match"] if r["id"] in ids else r["full_match"] for r in scope]
        t=[r["t12"]+(r["tshort"] if r["id"] in ids else r["tfull"]) for r in scope]
    return dict(n=n,accepted=len(ids),accepted_failed=bad,accepted_risk=bad/len(ids) if ids else None,
                missed_bad_accept=bad/max(1,sum(not r["early_ok"] for r in scope)),
                fallback=n-len(ids) if mode=="bypass" else n-len(ids)+bad,
                qualified=sum(yes),matched=sum(matched),seconds=sum(t),per_qualified=sum(t)/sum(yes) if sum(yes) else None)

@timer
def B():
    all_=read_amfr()
    models={"B1_Logistic":make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=300)),
            "B2_MLP":make_pipeline(StandardScaler(),MLPClassifier(hidden_layer_sizes=(16,),max_iter=250,random_state=12101))}
    scores=fit_scores(all_,models)
    test=[r for r in all_ if r["fold"]=="test"]
    train=[r for r in all_ if r["fold"]=="train" and r["available"]]
    cal_map={}
    for row in sorted((r for r in all_ if r["fold"]=="calibration"), key=lambda q:digest("B121 cal|"+q["id"])):
        cal_map.setdefault(row["c"],row)
    cal=list(cal_map.values())
    rules=[]
    base=metrics(test,[])
    historical=dict(seconds=sum(r["t12"]+r["told"] for r in test),qualified=sum(r["old_ok"] for r in test),
                    matched=sum(r["old_match"] for r in test),n=len(test),accepted=sum(r["old_route"]=="SHORT" for r in test))
    for name,pr in scores.items():
        grid=sorted(set(float(t) for t in np.quantile([pr[r["id"]] for r in train],[.2,.4,.6,.8,.95])))
        valid=[r for r in test if r["available"]]
        auc=float(roc_auc_score([not r["early_ok"] for r in valid],[pr[r["id"]] for r in valid]))
        fixed=.5
        initial=[r for r in test if r["available"] and pr[r["id"]]<=fixed]
        rules.append(dict(method=name+"_fixed",tau=fixed,AUC=auc,**metrics(test,initial)))
        checked=[]
        for tau in grid:
            acc=[r for r in cal if r["available"] and pr[r["id"]]<=tau]
            bad=sum(not r["early_ok"] for r in acc)
            joint_bad=sum(not (r["early_ok"] and r["early_match"]) for r in acc)
            checked.append(dict(tau=tau,n=len(acc),errors=bad,joint_error=joint_bad,
                         FWER_bound=cpupper(bad,len(acc),.05/max(1,len(grid)*len(scores))),
                         FWER_joint_bound=cpupper(joint_bad,len(acc),.05/max(1,len(grid)*len(scores))),
                         CRC_marginal=(bad+1)/(len(cal)+1)))
        for method,key in (("B3_CRC_unconditional","CRC_marginal"),("B4_LTT_selective","FWER_bound"),
                           ("B5_LTT_joint","FWER_joint_bound")):
            eligible=[r for r in checked if r[key]<=.05]
            tau=eligible[-1]["tau"] if eligible else -1.
            accepted=[r for r in test if r["available"] and pr[r["id"]]<=tau]
            rules.append(dict(method=method+"_"+name,tau=tau,AUC=auc,cal_grid=checked,
                test_CP_upper=cpupper(sum(not r["early_ok"] for r in accepted),len(accepted),.05),
                **metrics(test,accepted)))
    for r in rules:r["fraction_time_saving"]=1-r["seconds"]/base["seconds"]
    emit(H/"data/B_routes.csv",rules)
    decisive=any(r["method"].startswith("B4") and r["fraction_time_saving"]>=.1 and r["qualified"]>=base["qualified"] for r in rules)
    return dict(status="CONDITIONAL GO" if decisive else "STOP",history_B3=historical,full=base,cal_unique=len(cal),
                folds=dict(Counter(r["fold"] for r in all_)),minimum_accepted_zero_errors=math.ceil(math.log(.05/10)/math.log(.95)),
                rows=rules,warning="fixed-geometry B1 archive replay, bypass has zero extra feature acquisition cost")

@timer
def J():
    full=read_amfr()
    train=[r for r in full if r["fold"]=="train"]
    test=[r for r in full if r["fold"]=="test"]
    cal=[r for r in full if r["fold"]=="calibration"]
    routes={"J0_full":metrics(test,[]),"J1_fixed_short":metrics(test,[r for r in test if r["available"]]),
            "J1_fixed_short_fallback":metrics(test,[r for r in test if r["available"]],mode="fallback")}
    scores=fit_scores(full,{"LR":make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=300)),
        "HGB":HistGradientBoostingClassifier(max_iter=60,max_leaf_nodes=7,l2_regularization=2,random_state=12101)})
    for model,v in scores.items():
        for method in ("risk","profit"):
            def rank(r):
                p=1-v[r["id"]]
                if method=="risk":return p
                # Predicted full/short effort from cheap n, stage12 strata only.
                near=[q for q in train if int(q["x"][0])==int(r["x"][0]) and q["available"]]
                if not near:near=[q for q in train if q["available"]]
                arr=np.median([[q["tfull"],q["tshort"]] for q in near],axis=0)
                return float(p*arr[0]-arr[1])
            a={r["id"]:rank(r) for r in [*test,*cal] if r["available"]}
            grid=np.quantile([a[r["id"]] for r in cal if r["available"]],[.2,.4,.6,.8,.95])
            candidate=[(metrics(cal,[x for x in cal if x["available"] and a[x["id"]]>=t],"fallback")["seconds"],float(t)) for t in grid]
            candidate.append((metrics(cal,[])["seconds"],1e6))
            t=min(candidate)[1]
            routes[f"J_{method}_{model}"]=metrics(test,[r for r in test if r["available"] and a[r["id"]]>=t],"fallback")
    routes["J_archive_AMFR"]=dict(n=len(test),qualified=sum(r["old_ok"] for r in test),
           matched=sum(r["old_match"] for r in test),seconds=sum(r["t12"]+r["told"] for r in test),
           accepted=sum(r["old_route"] in ("SHORT","SHORT_THEN_FULL") for r in test))
    routes["J_archive_AMFR"]["per_qualified"]=routes["J_archive_AMFR"]["seconds"]/routes["J_archive_AMFR"]["qualified"]
    candidates=[r for r in test if r["available"]]
    for seed in (12101,12102,12103,12104,12105):
        rng=np.random.default_rng(seed)
        n=min(len(candidates),routes["J_archive_AMFR"]["accepted"])
        arm=metrics(test,[candidates[i] for i in rng.choice(len(candidates),n,replace=False)],"fallback")
        routes[f"J_random_{seed}"]=arm
    routes["J_oracle_zero_overhead"] = metrics(test,[r for r in test if r["available"] and r["early_ok"] and
         r["early_match"]>=r["full_match"] and r["tshort"]<r["tfull"]],"fallback")
    for row in routes.values():row["time_saving"]=1-row["seconds"]/routes["J0_full"]["seconds"]
    emit(H/"data/J_routes.csv",[dict(route=k,**r) for k,r in routes.items()])
    best=max((r["time_saving"] for k,r in routes.items() if k not in ("J0_full","J1_fixed_short","J_oracle_zero_overhead","J_archive_AMFR") and not k.startswith("J_random")
             and r["qualified"]>=routes["J0_full"]["qualified"]),default=0.)
    return dict(status="CONDITIONAL GO" if best>=.1 else "STOP",routes=routes,best_deployable_simulated_saving=best,
           warning="frozen-work replay; no simultaneous timing, new physics, or measured learned route")

def prefix_features(raw,length):
    out=raw.split()[:length]
    if len(out)<length:return None
    # Only facts visible in the prefix. Do not use the final length.
    atoms=[t for t in out if t.isalpha() and t[0].isupper() and len(t)<=2 and (len(t)==1 or t[1].islower())]
    nums=[int(t) for t in out if t.isdecimal()]
    edges=[]
    for i in range(len(out)-2):
        a,b,c=out[i:i+3]
        if a.isdecimal() and b.isdecimal() and len(c)==3 and all(t in "+-o" for t in c):
            edges.append((int(a),int(b),c))
    gset={p for i,j,t in edges for p in (i,j)}
    degree=Counter(p for i,j,t in edges for p in (i,j))
    return [len(atoms),len(set(atoms)),len(nums),len(edges),len(gset),len(gset)/max(len(atoms),1),max(nums,default=-1),
            sum(i==j for i,j,t in edges),sum(t=="ooo" for i,j,t in edges),len(set(edges)),sum(j>=len(atoms) for j in nums),
            max(degree.values(),default=0),sum(any(t[k]!="o" for _,_,t in edges) for k in range(3)),
            len(atoms)<=20,float(len(atoms)-len(gset))]

@timer
def D():
    root=E/"P102_periodic_graph_identifiability_transformer/data"
    unit={}
    no=0;contradictory=set()
    for tag in ("P96_P92","P96_P93","P101"):
        for r in jsonlines(root/(tag+".jsonl")):
            raw=r.get("raw"); group=r.get("composition_group")
            if not raw or not group:
                no+=1;continue
            status=r["status"]=="UNIQUE_CIF"
            h=r["raw_sha256"]
            if h in unit and unit[h]["y"]!=status:contradictory.add(h)
            unit.setdefault(h,dict(raw=raw,y=status,c=group,fold=fold(group),tag=tag))
    all_=[u for h,u in unit.items() if h not in contradictory]
    stats=[]
    for level in (48,96,"full"):
        data=[]
        for r in all_:
            rawlen=len(r["raw"].split())
            x=prefix_features(r["raw"],rawlen if level=="full" else level)
            if x is not None:
                data.append(r|dict(x=x))
        train,cal,test=([r for r in data if r["fold"]==fold_] for fold_ in ("train","calibration","test"))
        for name,m in (("logistic",make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=250))),
                       ("boosted",HistGradientBoostingClassifier(max_iter=75,max_leaf_nodes=15,l2_regularization=1,random_state=12101))):
            m.fit([r["x"] for r in train],[r["y"] for r in train])
            threshold=float(np.quantile([p for p,r in zip(m.predict_proba([r["x"] for r in cal])[:,1],cal,strict=True) if r["y"]],.01))
            pred=m.predict_proba([r["x"] for r in test])[:,1]
            y=np.array([r["y"] for r in test])
            prune=pred<threshold
            stats.append(dict(level=level,model=name,threshold=threshold,train=len(train),cal=len(cal),test=len(test),
                              AUC=float(roc_auc_score(y,pred)),AP_of_failure=float(average_precision_score(~y,1-pred)),
                              FN_prune_success=float(prune[y].mean()),failures_pruned=float(prune[~y].mean()),
                              number_pruned=int(prune.sum())))
    emit(H/"data/D_prefix_scores.csv",stats)
    passed=any(r["level"]!="full" and r["AUC"]>=.65 and r["FN_prune_success"]<=.01 and r["failures_pruned"]>=.20 for r in stats)
    return dict(status="CONDITIONAL GO" if passed else "STOP",data_rows=len(all_),missing_input=no,disagreeing_labels=len(contradictory),
                rows=stats,warning="observational endpoints not multiple repeated suffix rollouts; no intervention on C2")
