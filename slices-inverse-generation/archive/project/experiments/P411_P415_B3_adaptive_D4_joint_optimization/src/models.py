"""Grouped out-of-fold predictions from features observable before P96."""
from collections import defaultdict
from statistics import mean
from time import perf_counter
import numpy as np
from scipy.stats import spearmanr
from sklearn.linear_model import LogisticRegression,Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score,brier_score_loss,mean_absolute_error
from common import DIR, M, R, key, read, save, table
from features import graph_distance

ROLES=("valid","joint","p0","d01_cost","b3_cost")

def group_folds(pools):
    by=defaultdict(set)
    for p in pools:by[p["category"]].add(p["target"])
    return {target:i%4 for cat in sorted(by)
            for i,target in enumerate(sorted(by[cat],key=lambda s:key("P413 folds|"+s)))}

def observations(pools):
    out=[]
    for p in pools:
        for c,o in zip(p["candidates"],p["outcomes"],strict=True):
            out.append((p["target"],c,o))
    return out

def fits(observed):
    heads={}
    for name in ROLES:
        data=[(c["features"],o) for _,c,o in observed if c["eligible"] and
              (name not in ("joint","p0") or o["valid"])]
        x=[a for a,_ in data]
        if name in ("valid","joint"):
            y=np.array([int(o[name]) for _,o in data])
            if np.unique(y).size<2:
                heads[name]=float(y.mean())
                continue
            model=make_pipeline(StandardScaler(),LogisticRegression(C=1,solver="lbfgs",max_iter=2000,random_state=411415))
        else:
            y=[o["score"] or 0 for _,o in data] if name=="p0" else [
                np.log1p(o["cost"]["D01" if name=="d01_cost" else "B3"]["wall"]) for _,o in data]
            model=make_pipeline(StandardScaler(),Ridge(alpha=10))
        model.fit(x,y)
        heads[name]=model
    return heads

def export(heads):
    result={}
    for name,model in heads.items():
        if isinstance(model,float):
            result[name]=dict(constant=model)
            continue
        scale,head=model.steps[0][1],model.steps[1][1]
        result[name]=dict(mean=scale.mean_.tolist(),sd=scale.scale_.tolist(),
                          weights=np.asarray(head.coef_).reshape(-1).tolist(),
                          intercept=float(np.asarray(head.intercept_).reshape(-1)[0]))
    return result

def apply(coeffs, candidates):
    start=perf_counter()
    x=np.asarray([r["features"] for r in candidates])
    p=[]
    for i,c in enumerate(candidates):
        values={}
        for name,params in coeffs.items():
            if "constant" in params:
                val=params["constant"]
            else:
                val=float(((x[i]-params["mean"])/params["sd"])@params["weights"]+params["intercept"])
                if name in ("valid","joint"):
                    val=1/(1+np.exp(-np.clip(val,-40,40)))
                elif name.endswith("_cost"):
                    val=max(.015,float(np.expm1(val)))
                else:
                    val=float(np.clip(val,0,1))
            values[name]=float(val)
        if not c["eligible"]:
            values.update(valid=0.,joint=0.,p0=0.,d01_cost=.015,b3_cost=.015)
        p.append(values)
    return p,perf_counter()-start

def calibrate(pools):
    x=[];y=[]
    for p in pools:
        for i in range(8):
            for j in range(i):
                if p["outcomes"][i]["fingerprint"] and p["outcomes"][j]["fingerprint"]:
                    x.append(graph_distance(p["candidates"][i]["graph"],p["candidates"][j]["graph"]))
                    y.append(p["distance"][i][j])
    if not x: return [0,0]
    fit=Ridge(alpha=10).fit(np.array(x)[:,None],y)
    return [float(fit.intercept_),float(fit.coef_[0])]

def train(pools):
    begin=perf_counter()
    c=[p for p in pools if p["decode"]=="C2"]
    folds=group_folds(c)
    obs=observations(c)
    pred={}
    metrics=[]
    perf=[]
    div=[]
    for fold in range(4):
        keys={target for target,v in folds.items() if v==fold}
        train_rows=[r for r in obs if r[0] not in keys]
        heads=export(fits(train_rows))
        dist=calibrate([p for p in c if p["target"] not in keys])
        for p in c:
            if p["target"] not in keys:continue
            probabilities,elapsed=apply(heads,p["candidates"])
            pred[(p["target"],p["checkpoint"])]=(probabilities,dist,elapsed)
            for i,(q,o) in enumerate(zip(probabilities,p["outcomes"],strict=True)):
                if not p["candidates"][i]["eligible"]:continue
                metrics.append(dict(fold=fold,target=p["target"],valid=o["valid"],joint=o["joint"],
                    p_valid=q["valid"],p_joint_given_valid=q["joint"],p0_hat=q["p0"],p0=o["score"],
                    d01_hat=q["d01_cost"],b3_hat=q["b3_cost"],d01=o["cost"]["D01"]["wall"],b3=o["cost"]["B3"]["wall"]))
                for j in range(i):
                    if o["fingerprint"] and p["outcomes"][j]["fingerprint"]:
                        raw_distance=graph_distance(p["candidates"][i]["graph"],p["candidates"][j]["graph"])
                        div.append((raw_distance,float(np.clip(dist[0]+dist[1]*raw_distance,0,1)),p["distance"][i][j]))
    stats=[]
    for role,outcome,column,conditional in (
        ("valid","valid","p_valid",False),("joint_given_valid","joint","p_joint_given_valid",True)):
        r=[x for x in metrics if not conditional or x["valid"]]
        y=[x[outcome] for x in r]; p=[x[column] for x in r]
        stats.append(dict(fit=role,n=len(r),n_targets=32,roc_auc=roc_auc_score(y,p),brier=brier_score_loss(y,p),
                          positives=sum(y),mode="grouped OOF"))
    for actual,predicted in (("d01","d01_hat"),("b3","b3_hat"),("b3","d01_hat"),("d01","b3_hat"),("p0","p0_hat")):
        r=[x for x in metrics if x[actual] is not None]
        y=[x[actual] for x in r]; p=[x[predicted] for x in r]
        perf.append(dict(target=actual,predictor=predicted,n=len(r),mae=mean_absolute_error(y,p),
                         spearman=float(spearmanr(y,p).statistic),mode="grouped OOF"))
    ranks=[]
    for p in c:
        qualifying=[(q["cost"]["D01"]["wall"],q["cost"]["B3"]["wall"]) for q in p["outcomes"] if q["cost"]["B3"]["called"]]
        for (a,b),(c0,d) in __import__("itertools").combinations(qualifying,2):
            ranks.append((a-c0)*(b-d)<0)
    final=export(fits(obs))
    slope=calibrate(c)
    table(DIR[413]/"P413_Validity_Prediction.csv",stats)
    table(DIR[413]/"P413_Cost_Prediction.csv",perf)
    table(DIR[413]/"P413_Diversity_Proxy_Results.csv",[
        dict(metric="graph Jaccard",pair_count=len(div),mean_abs_error=float(mean(abs(x-z) for x,_,z in div)),
             spearman=float(spearmanr([x for x,_,_ in div],[z for _,_,z in div]).statistic)),
        dict(metric="calibrated graph distance",pair_count=len(div),mean_abs_error=float(mean(abs(y-z) for _,y,z in div)),
             spearman=float(spearmanr([y for _,y,_ in div],[z for _,_,z in div]).statistic))])
    table(DIR[413]/"P413_B3_Aware_Cost_Analysis.csv",[
        dict(equality="sign flip between D01 and B3 measured within-pool candidate pair",pairs=len(ranks),reversals=sum(ranks),
             fraction=mean(ranks),status="paired measured")])
    table(DIR[413]/"P413_Feature_Cost_Analysis.csv",[
        dict(scope="generated C2 candidate graph extraction",n=len(obs),median_s=float(np.median(
           [z[1]["feature_seconds"] for z in obs])),mean_s=mean(z[1]["feature_seconds"] for z in obs)),
        dict(scope="grouped CPU predictor per pool",n=len(pred),median_s=float(np.median([v[2] for v in pred.values()])),
             mean_s=mean(v[2] for v in pred.values())),
        dict(scope="pymatgen StructureMatcher wall, one offline pair set; per-node reveal fees used in replay",
             n=read(R/"development_matches.json")["compared"],build_wall_s=read(R/"development_matches.json")["wall_s"]),
        dict(scope="fit, cross validation and reports setup",n=4,elapsed_s=perf_counter()-begin)])
    save(M/"predictor_coefficients.json",dict(heads=final,geometry=slope,folds=folds,trained_targets=sorted(folds),
                                            sklearn_roles=ROLES,alpha=10,logistic_C=1))
    save(R/"oof_predictions.json",[
        dict(target=t,seed=s,predictions=p,calibration=d,cost_s=cost)
        for (t,s),(p,d,cost) in sorted(pred.items())])
    return pred
