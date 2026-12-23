"""Audit ordered candidate pools and solve the finite-source allocation Oracle."""
from collections import Counter,defaultdict
from itertools import combinations
import json
from pathlib import Path
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from core153 import *
from select111 import take

def history():
    p=[]
    for tag in ("P111","P115","P116","P135","P146"):
        q=next(EXP.glob(tag+"_*"))
        p.extend(sorted(q.glob("data/*/pools.json")))
    return p

def prefix_outcome(pool,n):
    r=pool["rows"][:n];d=[x[:n] for x in pool["distance"][:n]]
    ids,tr=take(r,d,"D4",3,pool["seed"],pool["target_id"])
    sel=[r[i] for i in ids]
    valid=[a for a in sel if a["valid"]]
    joint=[a for a in valid if a["joint"]]
    return len({a["e3"] for a in joint}),len(valid),len({a["e3"] for a in valid}),sum(a["eform_hit"] for a in sel),sum(a["gap_hit"] for a in sel),sum(a["joint"] for a in sel)

def dp(u,lo,avg):
    high=u.shape[1]-1; B=len(u)*avg
    v=np.full(B+1,-100000,dtype=np.int32);v[0]=0
    parent=[]
    for line in u:
        best=np.full(B+1,-100000,dtype=np.int32);k=np.zeros(B+1,dtype=np.int16)
        for j in range(lo,high+1):
            z=v[:-j]+line[j]
            use=z>best[j:]
            best[j:][use]=z[use]
            k[j:][use]=j
        parent.append(k);v=best
    left=B;chosen=[]
    for k in reversed(parent):
        j=int(k[left]);assert j>=lo
        chosen.append(j);left-=j
    assert left==0
    return np.asarray(chosen[::-1])

def feature(pool,k):
    r=pool["rows"][:k];a=r[0]
    counts=sum(x["valid"] for x in r)
    joint=sum(x["joint"] for x in r)
    uq=len({x["e3"] for x in r if x["valid"]})
    rj=len({x["e3"] for x in r if x["joint"]})
    fp=[float(pool["distance"][i][j]) for i,j in combinations(range(k),2) if r[i]["valid"] and r[j]["valid"]]
    come=[x["P0_error"] for x in r if x["P0_error"] is not None]
    f=[counts/k,joint/k,uq/k,rj/k,(counts-uq)/k,k,rj,min(come) if come else 3.,np.mean(fp) if fp else 0.,
      float(a["target"]),float(a["reference_gap"]),sum(x["raw_logical_tokens"] for x in r)/k]
    return f

def assign(pools,U,mode,model=None,lo=3,avg=4):
    n=len(pools);cap=U.shape[1]-1;alloc=np.full(n,lo,dtype=int)
    feats=np.asarray([[feature(p,k) for k in range(lo,cap)] for p in pools])
    predicts=model.predict(feats.reshape(-1,feats.shape[-1])).reshape(n,cap-lo) if model else None
    for t in range((avg-lo)*n):
        score=np.full(n,-np.inf)
        for i,k in enumerate(alloc):
            if k==cap:continue
            f=feats[i,k-lo]
            if mode=="valid_early_stop":score[i]=(f[0]<1)+(3-U[i,k])/4
            elif mode=="joint_unique_early_stop":score[i]=3-U[i,k]
            elif mode=="empirical":score[i]=(1+f[1]*k)/(2+k)*(3-U[i,k])
            elif mode=="ucb":score[i]=((1+f[1]*k)/(2+k)+np.sqrt(2*np.log(1+t)/k))*(3-U[i,k])
            elif mode=="mlp":score[i]=predicts[i,k-lo]
            else:raise ValueError(mode)
        alloc[int(np.argmax(score))]+=1
    return alloc

def main():
    out=SEC[1]
    audit=[]
    home=[]
    p116_raw=read(P[116]/"data/test/generated.json")
    model_by_record={r["record_id"]:r["training_seed"] for r in p116_raw}
    for p in history():
        q=read(p)
        grouped=Counter()
        for x in q:
            r=x["rows"];draw=[a["draw"] for a in r]
            basic=draw==list(range(len(r))) and len({a["seed"] for a in r})==1 and len({a["target_id"] for a in r})==1
            assert basic
            grouped[x["policy"],x["seed"],len(r)]+=1
            if p==P[116]/"data/test/pools.json" and x["policy"]=="C2" and all(model_by_record.get(a["id"])==9301 for a in r):
                home.append(x)
        audit.extend(dict(path=str(p),policy=k,stored_seed=s,n_draws=n,targets=m,sha256=sha(p)) for (k,s,n),m in grouped.items())
    table(out/"Data_Manifest.csv",audit)
    has_long=max(x["n_draws"] for x in audit)>8
    home=sorted(home,key=lambda x:identity("N01|"+x["rows"][0]["composition"]))
    assert len(home)==128 and len({p["rows"][0]["composition"] for p in home})==128
    replay=[]
    trainX=[];trainY=[]
    all_U=[]
    for j,p in enumerate(home):
        u=np.zeros((9,6),dtype=int)
        for k in range(3,9):
            u[k]=prefix_outcome(p,k)
            replay.append(dict(target=p["target_id"],comp=p["rows"][0]["composition"],split="Train" if j<64 else "Discovery",
                n=k,Q_unique=u[k,0],valid=u[k,1],unique=u[k,2],eform=u[k,3],gap=u[k,4],joint=u[k,5],
                actual_tokens=sum(r["raw_logical_tokens"] for r in p["rows"][:k])))
        all_U.append(u)
        if j<64:
            for k in range(3,8):
                trainX.append(feature(p,k));trainY.append(u[k+1,0]-u[k,0])
    from sklearn.neural_network import MLPRegressor
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    mdl=make_pipeline(StandardScaler(),MLPRegressor(hidden_layer_sizes=(16,),alpha=.1,max_iter=500,random_state=153))
    mdl.fit(trainX,trainY)
    U=np.asarray(all_U[64:])
    rr=[]
    alloc={}
    for avg in (4,8):
        methods=["fixed","oracle"] if avg==8 else ["fixed","oracle","valid_early_stop","joint_unique_early_stop","empirical","ucb","mlp"]
        for method in methods:
            j=np.arange(len(U))
            if method=="fixed":v=np.full(len(j),avg)
            elif method=="oracle":v=dp(U[:,:,0],3,avg)
            else:v=assign(home[64:],U[:,:,0],method,mdl if method=="mlp" else None,avg=avg)
            assert v.sum()==avg*len(v)
            alloc[f"{avg}_{method}"]=v.tolist()
            z=U[j,v,:];old=U[j,avg,:]
            rs=np.random.default_rng(15320261202).integers(len(v),size=(20000,len(v)))
            score=(z[:,0]-old[:,0])/3
            costs=[sum(r["raw_logical_tokens"] for r in p["rows"][:k]) for p,k in zip(home[64:],v,strict=True)]
            worst=sorted(range(len(j)),key=lambda kk:(-int((1-U[kk,8,0]/3)*100),home[64+kk]["target_id"]))[:16]
            rr.append(dict(mean_request=avg,policy=method,groups=len(j),n_requests=int(v.sum()),logical_tokens=sum(costs),
                qualified_unique=float(z[:,0].mean()/3),delta_vs_fixed=float(score.mean()),lo=float(np.quantile(score[rs].mean(1),.025)),
                hi=float(np.quantile(score[rs].mean(1),.975)),valid=float(z[:,1].mean()/3),unique=float(z[:,2].mean()/3),
                joint=float(z[:,5].mean()/3),budget_min=int(v.min()),budget_max=int(v.max()),min_oracle_defined=True,
                hard_archive_subset_qualified=float(z[worst,0].mean()/3)))
    table(out/"prefix_trajectory_outcomes.csv",replay)
    table(out/"Strong_Baseline_Comparison.csv",rr)
    save(out/"allocations.json",alloc)
    deltas=np.diff(np.asarray(all_U)[:,3:,0],axis=1)
    save(out/"oracle_receipt.json",dict(groups=128,train=64,discovery=64,over8_source=bool(has_long),known_target_budget_mean=8,
         support_max=max(x["n_draws"] for x in audit),boundary_stats=Counter(map(int,deltas.ravel())),
         N01_main_policy_identifiable=False if not has_long else None, source_seed_semantics="P116 9301 is sole model in this replay; other model seeds not concatenated"))
    print(rr,flush=True)

if __name__=="__main__":main()
