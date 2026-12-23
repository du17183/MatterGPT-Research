"""Three-seed, composition-weighted action-cost and risk models on the RTX 4090."""
import csv
from collections import Counter
from pathlib import Path
import argparse
import hashlib
import json
import pickle
from time import perf_counter,process_time

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from sklearn.ensemble import ExtraTreesRegressor, ExtraTreesClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.dummy import DummyClassifier

p=argparse.ArgumentParser()
p.add_argument("lab",type=Path)
p.add_argument("--epochs",type=int,default=48)
p.add_argument("--seed",type=int,nargs="+",default=[46601,46602,46603])
o=p.parse_args()
e=o.lab
device=torch.device("cuda:0")
torch.set_num_threads(1)
torch.set_float32_matmul_precision("highest")
assert torch.cuda.is_available()
out=e/"models"
data=[]
for f in sorted((e/"datasets/counterfactual").glob("*.json")):
    for r in json.loads(f.read_text()):
        assert r["split"] in ("D_train","D_dev","D_cal")
        r["label_source"]=str(f.relative_to(e))
        data.append(r)
spl={sp:[r for r in data if r["split"]==sp] for sp in ("D_train","D_dev","D_cal")}
for sp,rr in spl.items():
    print(sp,"states",len(rr),"composition",len({r["composition"] for r in rr}),flush=True)
    if not rr:
        raise ValueError(f"No recoverable states in {sp}")
for a,b in (("D_train","D_dev"),("D_train","D_cal"),("D_dev","D_cal")):
    assert not {r["composition"] for r in spl[a]}&{r["composition"] for r in spl[b]}
features=np.array([r["features"] for r in data],dtype=np.float32)
raw=np.array([[r["actions"][a]["wall"] for a in ("reuse","full")] for r in data])
risk=np.array([[r["actions"][a]["quality_risk"] for a in ("reuse","full")] for r in data],dtype=np.float32)
cost=np.log(np.maximum(8.e-6,raw)).astype(np.float32)
actual=np.array([[r["actions"][a]["risk_adjusted_seconds"] for a in ("reuse","full")] for r in data])
train_idx=np.array([i for i,r in enumerate(data) if r["split"]=="D_train"])
index={sp:np.array([i for i,r in enumerate(data) if r["split"]==sp]) for sp in spl}
mu=features[train_idx,-1].mean(0)
sd=features[train_idx,-1].std(0).clip(.04)
scale=np.maximum(.2,cost[train_idx].std(0)).astype("float32")
mean=cost[train_idx].mean(0)
expected=np.clip((cost-mean)/scale,-10.,10.)
counts=Counter(data[i]["composition"] for i in train_idx)
weights=np.array([1./counts[data[i]["composition"]] for i in train_idx],dtype=np.float32)
weights/=weights.mean()
x,y,rk,ym=[torch.as_tensor(v,device=device) for v in (features,expected,risk,actual.astype(np.float32))]
rows=[]
forecasts=[]
stack_dim=features.shape[-1]

class Controller(nn.Module):
    def __init__(self,model):
        super().__init__()
        self.mode=model
        self.register_buffer("mu",torch.from_numpy(mu))
        self.register_buffer("sd",torch.from_numpy(sd))
        self.register_buffer("y_mean",torch.from_numpy(mean))
        self.register_buffer("y_scale",torch.from_numpy(scale))
        if model=="MLP":
            self.layers=nn.Sequential(nn.Linear(stack_dim,64),nn.SiLU(),nn.Linear(64,32),nn.SiLU())
            self.out=nn.Linear(32,4)
        elif model=="GRU":
            self.layers=nn.GRU(stack_dim,40,batch_first=True,num_layers=1)
            self.out=nn.Linear(40,4)
        else:
            self.projection=nn.Linear(stack_dim,64)
            self.position=nn.Parameter(torch.zeros((8,64)))
            self.layers=nn.TransformerEncoder(nn.TransformerEncoderLayer(64,4,128,dropout=0.,batch_first=True,
                                      norm_first=True,activation="gelu"),2,enable_nested_tensor=False)
            self.out=nn.Linear(64,4)

    def latent(self,x):
        z=torch.clamp((x-self.mu)/self.sd,-10.,10.)
        padded=(x==0).all(-1)
        z=z.masked_fill(padded[:,:,None],0.)
        if self.mode=="MLP":
            hidden=self.layers(z[:,-1])
        elif self.mode=="GRU":
            hidden=self.layers(z)[0][:,-1,:]
        else:
            hidden=self.layers(self.projection(z)+self.position,src_key_padding_mask=padded)[:,-1,:]
        return self.out(hidden)

    def forward(self,x):
        out=self.latent(x)
        confidence=(((x[:,-1]-self.mu)/self.sd).abs()<7.).all(-1)
        return out[:,:2]*self.y_scale+self.y_mean,out[:,2:].sigmoid(),confidence

def metrics(model,seed,sp,pred,risks,valid,wall,cpu,pk,params):
    ids=index[sp]
    if pred.shape!=(len(ids),2):
        raise ValueError("Unexpected model score shape")
    if not np.isfinite(pred).all() or not np.isfinite(risks).all():
        raise ValueError(f"Non-finite score {model}/{seed}/{sp}")
    actual_pick=np.argmin(actual[ids],axis=1)
    pick=np.argmin(np.where(risks<.45,pred,np.inf),axis=1)
    reliable=valid&(risks.min(axis=1)<.45)&(np.abs(pred[:,1]-pred[:,0])>=.06)
    base_pick=np.zeros(len(pred),dtype=int)
    for j,k in enumerate(ids):
        ff=features[k,-1]
        base_pick[j]=int((ff[10]>=3 and ff[11]>0 and np.expm1(ff[3])>.60) or
                         (ff[9]>=2 and (np.expm1(ff[3])>.75 or ff[7]<.25)))
    choice=np.where(reliable,pick,base_pick)
    row=np.arange(len(ids))
    regret=actual[ids][row,choice]-actual[ids].min(axis=1)
    stats=dict(model=model,seed=seed,split=sp,states=len(pred),compositions=len({data[k]["composition"] for k in ids}),
               decision_accuracy=float(np.mean(choice==actual_pick)),cost_log_mae=float(np.mean(abs(pred-cost[ids]))),
               mean_regret_ms=float(np.mean(regret)*1000.),rule_mean_regret_ms=float(1000*np.mean(actual[ids][row,base_pick]-actual[ids].min(axis=1))),
               risk_brier=float(np.mean((risks-risk[ids])**2)),policy_risk=float(risk[ids][row,choice].mean()),
               action_net_fraction=float(reliable.mean()),gpu_wall_s=wall,cpu_core_s=cpu,peak_alloc_bytes=pk,params=params)
    rows.append(stats)
    for j,k in enumerate(ids):
        forecasts.append(dict(method=model,seed=seed,split=sp,state_id=data[k]["state_id"],
                              composition=data[k]["composition"],chosen=int(choice[j]),label=int(actual_pick[j]),
                              backoff=not bool(reliable[j]),regret_s=regret[j]))
    print(json.dumps(stats),flush=True)

for seed in o.seed:
    v=(features[:,-1]-mu)/sd
    ytrue=np.argmin(actual,axis=1)
    for name in ("Logistic","ExtraTrees"):
        t,c=perf_counter(),process_time()
        if name=="Logistic":
            model=LogisticRegression(random_state=seed,max_iter=300) if len(np.unique(ytrue[train_idx]))==2 else DummyClassifier(strategy="most_frequent")
            model.fit(v[train_idx],ytrue[train_idx],sample_weight=weights)
            core=(model,[])
        else:
            model=ExtraTreesRegressor(n_estimators=60,max_depth=8,min_samples_leaf=5,n_jobs=1,random_state=seed)
            model.fit(v[train_idx],cost[train_idx],sample_weight=weights)
            cls=[]
            for k in range(2):
                rf=ExtraTreesClassifier(n_estimators=60,max_depth=8,min_samples_leaf=5,n_jobs=1,random_state=seed+k)
                rf.fit(v[train_idx],risk[train_idx,k].astype(int),sample_weight=weights)
                cls.append(rf)
            core=(model,cls)
        runtime,cp=perf_counter()-t,process_time()-c
        with (out/f"{name}_{seed}.pickle").open("wb") as f:
            pickle.dump(dict(name=name,model=core,mu=mu,sd=sd,base_risk=risk[train_idx].mean(0)),f)
        for sp in ("D_dev","D_cal"):
            vids=v[index[sp]]
            if name=="Logistic":
                prob=np.zeros((len(vids),2),dtype=float)
                prob[:,model.classes_]=model.predict_proba(vids)
                predict=-np.log(prob.clip(1e-6))
                risks=np.broadcast_to(risk[train_idx].mean(0),predict.shape)
            else:
                predict=model.predict(vids)
                rr=[]
                for rf in core[1]:
                    prediction=rf.predict_proba(vids)
                    rr.append(prediction[:,list(rf.classes_).index(1)] if 1 in rf.classes_ else np.zeros(len(vids)))
                risks=np.column_stack(rr)
            metrics(name,seed,sp,predict,risks,np.max(abs(vids),axis=1)<7,0.,cp,0,0)
    for name in ("MLP","GRU","Transformer"):
        torch.manual_seed(seed)
        gen=np.random.default_rng(seed)
        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats()
        began,cpu=perf_counter(),process_time()
        model=Controller(name).to(device).train()
        opt=torch.optim.AdamW(model.parameters(),lr=1.e-3,weight_decay=1e-2)
        train_weight=torch.from_numpy(weights).to(device)
        for ep in range(o.epochs):
            permutation=gen.permutation(len(train_idx))
            for j in range(0,len(permutation),128):
                idx=permutation[j:j+128]
                k=torch.as_tensor(train_idx[idx],device=device)
                pr=model.latent(x[k])
                cost_loss=F.smooth_l1_loss(pr[:,:2],y[k],reduction="none").mean(-1)
                risks=F.binary_cross_entropy_with_logits(pr[:,2:],rk[k],reduction="none").mean(-1)
                desired=(ym[k,1]<ym[k,0]).to(pr.dtype)
                logit=pr[:,0]-pr[:,1]
                stronger=(abs(ym[k,0]-ym[k,1])>1.e-4).to(pr.dtype)
                ranking=F.binary_cross_entropy_with_logits(logit,desired,reduction="none")*stronger
                loss=(train_weight[idx]*(cost_loss+.70*risks+.30*ranking)).mean()
                opt.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(),2.)
                opt.step()
        model.eval()
        torch.cuda.synchronize()
        elapsed,cp,pk=perf_counter()-began,process_time()-cpu,torch.cuda.max_memory_allocated()
        params=sum(z.numel() for z in model.parameters())
        with torch.inference_mode():
            for sp in ("D_dev","D_cal"):
                digits=x[index[sp]]
                zz,ss,vv=model(digits)
                metrics(name,seed,sp,zz.cpu().numpy(),ss.cpu().numpy(),vv.cpu().numpy(),elapsed,cp,pk,params)
        model=model.cpu().eval()
        with torch.inference_mode():
            captured=torch.jit.trace(model,torch.tensor(features[train_idx[:2]]),check_trace=False)
            check=torch.tensor(features[index["D_dev"][:3]])
            for baseline,compiled in zip(model(check),captured(check)):
                if baseline.dtype==torch.bool:
                    assert torch.equal(baseline,compiled)
                else:
                    assert torch.allclose(baseline,compiled,rtol=1e-5,atol=1e-5)
            captured.save(str(out/f"{name}_{seed}.pt"))
        torch.save(model.state_dict(),out/f"{name}_{seed}.weights")
        with (out/"training_metrics.csv").open("w") as f:
            w=csv.DictWriter(f,list(rows[0]))
            w.writeheader()
            w.writerows(rows)
with (out/"state_prediction_manifest.csv").open("w") as f:
    w=csv.DictWriter(f,list(forecasts[0]))
    w.writeheader()
    w.writerows(forecasts)
with (out/"training_config.json").open("w") as fp:
    json.dump(dict(torch=torch.__version__,gpu=torch.cuda.get_device_name(),epochs=o.epochs,seeds=o.seed,
          state_cost_horizon_steps=6,train_n=len(train_idx),data_input_id=hashlib.sha256(
              "\n".join(sorted(r["state_fingerprint"] for r in data)).encode()).hexdigest()),fp,indent=2)
