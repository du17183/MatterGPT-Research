"""Train, checkpoint, and evaluate paired small predictors on fixed splits."""
import argparse
from collections import Counter, defaultdict
import json
from time import perf_counter
import numpy as np
import torch
from sklearn.linear_model import Ridge
from sklearn.metrics import roc_auc_score,average_precision_score
from sklearn.model_selection import GroupKFold
from data189 import dump,write_csv,sha
from paths206 import D,R,REPORT
from data206 import SPLITS
from prob207 import Encoder,fit_loss,inference,density_nll

MODES=[("MLP",k) for k in ("V2","V3","V4","V5")]+[(enc,k) for enc in ("DeepSets","Transformer") for k in ("V2","V4")]


class Data:
    def __init__(self,path):
        from conditional import PMD
        self.rows=[r for r in json.loads(path.read_text()) if r["split"] in SPLITS]
        self.vocab=json.loads((PMD/"domain.json").read_text())["elements"]
        ids={v:i for i,v in enumerate(self.vocab)}
        n=len(self.rows)
        count=np.zeros((n,len(ids)),np.float32)
        idx=np.zeros((n,20),np.int64)
        mult=np.zeros((n,20),np.float32)
        for i,q in enumerate(self.rows):
            for k,(el,c) in enumerate(sorted(q["absolute_counts"].items())):
                count[i,ids[el]]=c
                idx[i,k]=ids[el]+1
                mult[i,k]=c
        self.target=np.array([[r["target_E"],r["target_B"]] for r in self.rows])
        prop=np.array([[r["E"],r["B"]] for r in self.rows],dtype=np.float64)
        self.prop=prop
        self.ok=np.asarray([r["R"] for r in self.rows],dtype=np.float32)
        self.joint=np.asarray([r["J"] for r in self.rows],dtype=np.float32)
        self.groups=np.array([r["target_id"] for r in self.rows])
        self.split={f:np.flatnonzero([v["split"]==f for v in self.rows]) for f in SPLITS}
        train=self.split["Train"]
        self.loc=self.target[train].mean(0)
        self.std=self.target[train].std(0).clip(.05)
        yt=(self.target-self.loc)/self.std
        z=prop[train]
        ok=np.isfinite(z).all(1)
        et=z[ok,0]
        bt=np.log(np.abs(z[ok,1][z[ok,1]!=0]))
        self.scale=[float(v) for v in (et.mean(),et.std().clip(.05),bt.mean(),bt.std().clip(.1))]
        self.x=tuple(torch.from_numpy(q) for q in (count,idx,mult,yt.astype(np.float32)))
        size=count.sum(1,keepdims=True)
        self.desc=np.column_stack((count/size, size.__array__().reshape(-1)/20, yt))
        self.labels=torch.from_numpy(prop.astype(np.float32))
        self.R=torch.from_numpy(self.ok)
        self.J=torch.from_numpy(self.joint)
        self.targets=torch.from_numpy(self.target).float()
        combos=Counter((v["split"],v["target_id"],v["composition"]) for v in self.rows)
        self.weight=torch.tensor([1/np.sqrt(combos[v["split"],v["target_id"],v["composition"]])
            for v in self.rows],dtype=torch.float32)
        self.r_prior=float(self.ok[train].mean())
        self.j_prior=float(self.joint[train].mean())


def terms(y,p):
    p=np.clip(p,1e-6,1-1e-6)
    return -(y*np.log(p)+(1-y)*np.log1p(-p))


def mean_by_target(values,groups):
    return float(np.mean([values[groups==g].mean() for g in sorted(set(groups))]))


def metrics(y,p,group):
    if not len(y): return {}
    a={"n":len(y),"targets":len(set(group)),"events":int(y.sum()),"brier":mean_by_target((y-p)**2,group),
       "log_loss":mean_by_target(terms(y,p),group),"roc_auc":None,"pr_auc":None}
    if 0<y.sum()<len(y):
        a.update(roc_auc=roc_auc_score(y,p),pr_auc=average_precision_score(y,p))
    return a


def conform(a):
    return {k:v.detach().cpu().numpy() for k,v in a.items()}


def simple(data):
    tr=data.split["Train"]
    X=data.desc
    good=tr[np.isfinite(data.prop[tr]).all(1)]
    def model(alpha): return Ridge(alpha=alpha)
    # Residual distribution from train-target out-of-fold composition regression.
    residual=np.zeros_like(data.prop[good])
    for a,b in GroupKFold(5).split(good,groups=data.groups[good]):
        z=model(4.).fit(X[good[a]],data.prop[good[a]])
        residual[b]=data.prop[good[b]]-z.predict(X[good[b]])
    reg=model(4.).fit(X[good],data.prop[good])
    pred=reg.predict(X)
    error=np.abs(pred[:,None,:]+residual[None,:,:]-data.target[:,None,:])
    window=(error<=np.array([.35,.50])).all(-1).mean(1)
    hp=np.quantile(residual,[.05,.95],axis=0)
    out={
        "V0_constant":{"R":np.full(len(X),data.r_prior),"J":np.full(len(X),data.j_prior)},
        "V1_ridge":{"R":np.full(len(X),data.r_prior),"J":data.r_prior*window,"median":pred,
            "low":pred+hp[0],"high":pred+hp[1],"property_window":window},
    }
    dist=np.abs(X[:,None,:-2]-X[None,tr,:-2]).sum(-1)+.60*np.linalg.norm(X[:,None,-2:]-X[None,tr,-2:],axis=2)
    nn=np.argsort(dist,axis=1,kind="stable")
    vv=data.split["Validation"]
    valid=[]
    for m in (8,16,32):
        ind=nn[:,:m]
        d=np.take_along_axis(dist,ind,axis=1)
        weight=np.exp(-d)
        route=tr[ind]
        a={}
        for k,y in (("R",data.ok),("J",data.joint)):
            a[k]=(.5+(weight*y[route]).sum(1))/(1+weight.sum(1))
        s=mean_by_target(terms(data.joint[vv],a["J"][vv]),data.groups[vv])
        valid.append((s,m,a))
    _,m,a=min(valid,key=lambda a:a[0])
    out[f"Nearest_{m}"]=a
    tcost=np.array([r["downstream_worker_cost_s"] for r in data.rows])
    Z=model(4.).fit(X[tr],np.log1p(tcost[tr]))
    cost=np.maximum(0,np.expm1(Z.predict(X)))
    write_csv(data.out/"Cost_And_Regression.csv",[
        dict(split=k,n=len(s),cost_mae=float(np.abs(tcost[s]-cost[s]).mean()) if len(s) else None,
             cost_constant_mae=float(np.abs(tcost[s]-np.median(tcost[tr])).mean()) if len(s) else None)
        for k,s in data.split.items()])
    return out


def single(data,style,variant,seed,curve):
    torch.manual_seed(seed)
    m=Encoder(style,len(data.vocab))
    opt=torch.optim.AdamW(m.parameters(),lr=.0025,weight_decay=.006)
    ix=data.split["Train"]
    val=data.split["Validation"]
    rng=np.random.default_rng(seed)
    def get(i):
        return m(*(x[i] for x in data.x))
    h=data.out/f"{style}_{variant}_{seed}"
    h.mkdir()
    begin=perf_counter()
    best=float("inf")
    for ep in range(1,81):
        m.train()
        order=rng.permutation(ix)
        ls=[]
        for chunk in np.array_split(order,int(np.ceil(len(order)/32))):
            out=get(chunk)
            loss,lv,lj=fit_loss(out,data.labels[chunk],data.R[chunk],data.J[chunk],data.weight[chunk],variant,data.scale)
            assert torch.isfinite(loss)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()
            ls.append((float(loss.detach()),float(lv.detach()),float(lj.detach()) if lj is not None else np.nan))
        if ep not in (1,10,20,40,80): continue
        m.eval()
        with torch.inference_mode():
            z=get(val)
            a=conform(inference(z,data.targets[val],variant,data.scale,data.r_prior))
            v=mean_by_target(terms(data.joint[val],a["J"]),data.groups[val])
        ck=None
        if ep in (20,40,80):
            ck=h/f"epoch{ep}.pt"
            torch.save(m.state_dict(),ck)
            if v<best:
                best=v;chosen=ck;best_ep=ep
        avg=np.asarray(ls)
        curve.append(dict(style=style,variant=variant,seed=seed,epoch=ep,exposure=ep*len(ix),
            valid_label_n=len(ix),property_label_n=int(np.isfinite(data.prop[ix]).all(1).sum()),
            loss=float(avg[:,0].mean()),train_R_BCE=float(avg[:,1].mean()),
            train_property_loss=float(avg[:,2].mean()) if np.isfinite(avg[:,2]).any() else None,
            validation_J_logloss=v,parameters=sum(p.numel() for p in m.parameters()),
            checkpoint=str(ck.relative_to(R)) if ck else None,checkpoint_sha=sha(ck) if ck else None,
            elapsed=perf_counter()-begin))
    m.load_state_dict(torch.load(chosen,weights_only=True,map_location="cpu"),strict=True)
    m.eval()
    with torch.inference_mode():
        z=get(np.arange(len(data.rows)))
        a=conform(inference(z,data.targets,variant,data.scale,data.r_prior,extra=True))
        if variant in ("V3","V4"):
            prop=data.labels
            k=np.isfinite(data.prop).all(1)
            nll=np.full(len(prop),np.nan)
            nll[k]=density_nll(z[k],prop[k],variant,data.scale).numpy()
            a["nll"]=nll
    rel=str(chosen.relative_to(R))
    dump(h/"selected.json",dict(checkpoint=rel,sha=sha(chosen),best_ep=best_ep,validation_ll=best))
    return a,dict(style=style,variant=variant,file=rel,sha=sha(chosen),seed=seed,ep=best_ep)


def calibration(rows,model,kind,scope,y,p,groups):
    for b in range(10):
        k=(p>=b/10)&((p<(b+1)/10) if b!=9 else p<=1)
        rows.append(dict(model=model,split=scope,head=kind,bin_index=b,n=int(k.sum()),
            targets=len(set(groups[k])),observed=float(y[k].mean()) if k.any() else None,
            predicted=float(p[k].mean()) if k.any() else None))


def target_rank(data,input_idx,pred):
    groups=data.groups[input_idx]
    z=[]
    for g in sorted(set(groups)):
        j=input_idx[groups==g]
        order=j[np.argsort(-pred[j],kind="stable")[:3]]
        z.append(float(data.joint[order].mean()))
    return float(np.mean(z)) if z else None


def paired(data,a,b,index,quantity="log_loss"):
    y=data.joint[index]
    if quantity=="log_loss":
        v=terms(y,b[index])-terms(y,a[index])
    else:
        v=(b[index]-y)**2-(a[index]-y)**2
    keys=data.groups[index]
    bucket=np.array([v[keys==q].mean() for q in sorted(set(keys))])
    assert len(bucket)>=2
    gen=np.random.default_rng(206210)
    ps=bucket[gen.integers(0,len(bucket),(20000,len(bucket)))].mean(1)
    return dict(improvement=float(bucket.mean()),lo=float(np.quantile(ps,.025)),hi=float(np.quantile(ps,.975)),targets=len(bucket))


def run(mode):
    base=D/f"{mode}_dataset.json"
    data=Data(base)
    data.out=R/"models"/mode
    data.out.mkdir()
    warm=perf_counter()
    curves=[]; manifests=[]; models=simple(data)
    for style,kind in MODES:
        pair=[]
        for seed in (20601,20602):
            v,entry=single(data,style,kind,seed,curves)
            pair.append(v);manifests.append(entry)
        avg={k:(pair[0][k]+pair[1][k])/2 for k in pair[0]}
        if "nll" in avg:
            d0,d1=pair[0]["nll"],pair[1]["nll"]
            good=np.isfinite(d0)&np.isfinite(d1)
            avg["nll"][good]=-np.logaddexp(-d0[good],-d1[good])+np.log(2)
        label=f"{style}_{kind}"
        models[label]=avg
        if kind=="V4":
            models[label+"_rho0"]={"J":avg["J_indcov"],"R":avg["R"]}
            models[label+"_no_R"]={"J":avg["J_no_R"],"R":avg["R"]}
        print(mode,label,perf_counter()-warm,flush=True)
    output=[];cal=[];raw=[]
    for name,a in models.items():
        for scope,index in data.split.items():
            if len(index)==0: continue
            groups=data.groups[index]
            for kind,y in (("R",data.ok),("J",data.joint)):
                p=a[kind][index]
                output.append(dict(model=name,split=scope,head=kind,**metrics(y[index],p,groups),
                     top3_J=target_rank(data,index,a["J"]) if kind=="J" else None))
                calibration(cal,name,kind,scope,y[index],p,groups)
            if "property_window" in a:
                ok=index[np.isfinite(data.prop[index]).all(1)]
                output.append(dict(model=name,split=scope,head="W_given_R",**metrics(
                    data.joint[ok],a["property_window"][ok],data.groups[ok])))
                calibration(cal,name,"W_given_R",scope,data.joint[ok],a["property_window"][ok],data.groups[ok])
            fine=index[np.isfinite(data.prop[index]).all(1)]
            if "median" in a and len(fine):
                e=np.abs(data.prop[fine]-a["median"][fine])
                q=dict(model=name,split=scope,head="Property",n=len(fine),mae_E=float(e[:,0].mean()),mae_B=float(e[:,1].mean()))
                if "low" in a:
                    inside=(data.prop[fine]>=a["low"][fine])&(data.prop[fine]<=a["high"][fine])
                    q.update(coverage_E=float(inside[:,0].mean()),coverage_B=float(inside[:,1].mean()))
                if "nll" in a: q["joint_nll"]=float(a["nll"][fine].mean())
                output.append(q)
        for i,r in enumerate(data.rows):
            raw.append(dict(model=name,request_id=r["request_id"],split=r["split"],target_id=r["target_id"],
                R=int(data.ok[i]),J=int(data.joint[i]),pred_R=float(a["R"][i]),pred_J=float(a["J"][i]),
                pred_window=float(a["property_window"][i]) if "property_window" in a else None))
    for q in output:
        if q["head"] not in ("R","J","W_given_R"): continue
        cells=[z for z in cal if z["model"]==q["model"] and z["split"]==q["split"] and z["head"]==q["head"] and z["n"]]
        q["ECE10"]=sum(z["n"]*abs(z["observed"]-z["predicted"]) for z in cells)/max(1,sum(z["n"] for z in cells))
    val=data.split["Validation"]
    test=np.sort(np.r_[data.split["Test_target"],data.split["Test_both"]])
    baseline_names=[k for k in models if k.startswith(("V0","V1","Nearest"))]
    val_score=lambda k: mean_by_target(terms(data.joint[val],models[k]["J"][val]),data.groups[val])
    baseline=min(baseline_names,key=val_score)
    compares=[]
    for k,a in models.items():
        for b in (baseline,"MLP_V2","MLP_V3"):
            if k==b: continue
            for label,index in (("unseen_target_pooled",test),("composition",data.split["Test_composition"]),
                                ("double",data.split["Test_both"]),("target_only",data.split["Test_target"])):
                if len(set(data.groups[index]))<2: continue
                for f in ("log_loss","brier"):
                    compares.append(dict(candidate=k,baseline=b,split=label,metric=f,**paired(data,a["J"],models[b]["J"],index,f)))
    write_csv(data.out/"Learning_Curves.csv",curves)
    write_csv(data.out/"Scores.csv",output)
    write_csv(data.out/"Calibration.csv",cal)
    write_csv(data.out/"Predictions.csv",raw)
    write_csv(data.out/"Contrasts.csv",compares)
    dump(data.out/"identity.json",dict(data_sha=sha(base),script_sha=sha(__import__("pathlib").Path(__file__)),
        vocab=data.vocab,y_loc=data.loc.tolist(),y_scale=data.std.tolist(),property_scale=data.scale,
        r_prior=data.r_prior,selected=manifests,wall_s=perf_counter()-warm,baseline=baseline))
    lc={(r["candidate"],r["baseline"],r["split"],r["metric"]):r for r in compares}
    def direction(a,b,delta=.01):
        t=lc[a,b,"unseen_target_pooled","log_loss"]
        h=lc[a,b,"unseen_target_pooled","brier"]
        return t["lo"]>0 and t["improvement"]>=delta and h["improvement"]>=0
    # Select every family candidate by validation before seeing tests. Only one is tested.
    candidates=["MLP_V2","MLP_V3","MLP_V4","MLP_V5","DeepSets_V2","DeepSets_V4","Transformer_V2","Transformer_V4"]
    primary=min(candidates,key=val_score)
    binary=min([k for k in candidates if k.endswith("V2")],key=val_score)
    binary_released=val_score(binary)<val_score(baseline) and direction(binary,baseline)
    primary_released=val_score(primary)<val_score(baseline) and direction(primary,baseline)
    released=primary_released or binary_released
    pkey=lambda k:next(x for x in output if x["model"]==k and x["split"]=="Test_both" and x["head"]=="Property")["joint_nll"]
    h=direction("MLP_V4","MLP_V2") and direction("MLP_V4","MLP_V3") and pkey("MLP_V4")<pkey("MLP_V3")
    dump(data.out/"decision.json",dict(status="COMPLETE",mode=mode,candidate=primary,baseline=baseline,
        best_neural_validation_logloss=val_score(primary),best_baseline_validation_logloss=val_score(baseline),
        logloss=lc[primary,baseline,"unseen_target_pooled","log_loss"],brier=lc[primary,baseline,"unseen_target_pooled","brier"],
        released=released,primary_released=primary_released,binary_candidate=binary,binary_released=binary_released,
        joint_mechanism_gate=h,history_tests_govern_release=False))
    print("GATE",mode,primary,baseline,released,h,flush=True)


if __name__=="__main__":
    torch.set_num_threads(1)
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=("history","union"))
    run(parser.parse_args().mode)
