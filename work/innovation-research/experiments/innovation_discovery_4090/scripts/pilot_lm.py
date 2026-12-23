"""Paired, held-development next-token screen with real frozen MatterGPT features."""
import argparse
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from time import perf_counter, process_time

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

p=argparse.ArgumentParser()
for name in ("repo","exp","upstream","weights"):
    p.add_argument(name,type=Path)
a=p.parse_args()
repo,exp,upstream=a.repo,a.exp,a.upstream
arc=repo/"archive/project/experiments"
sys.path.insert(0,str(arc/"P30_constrained_curriculum/src"))
sys.path.insert(0,str(upstream/"src"))
sys.path.insert(0,str(repo/"archive/project/p15_20261122/src"))
from mask30 import Masks, Prefix
from constraints import Grammar

device=torch.device("cuda:0")
assert torch.cuda.is_available()
assert torch.__version__=="2.9.0+cu128"
torch.set_num_threads(1)
torch.manual_seed(446)
torch.set_float32_matmul_precision("highest")
mfile=upstream/"MatterGPT/1_train_generate/model.py"
loader=importlib.util.spec_from_file_location("pilot_mattergpt",mfile)
m=importlib.util.module_from_spec(loader)
loader.loader.exec_module(m)
g=Grammar(json.loads(next(arc.glob("P100_*/manifests/vocabulary.json")).read_text()))
masks=Masks(g)
nprop=1
phases={"header":0,"atoms":1,"edge":2,"second":3,"image":4}
systems=("triclinic","monoclinic","orthorhombic","tetragonal","trigonal","hexagonal","cubic")
model=m.MatterGPT(m.MatterGPTConfig(vocab_size=183,block_size=415,n_layer=8,n_head=8,n_embd=512,sym_dim=7,num_props=nprop))
file=a.weights/"mattergpt-p115-mle-seed9301-step2000.pt"
assert hashlib.sha256(file.read_bytes()).hexdigest()=="f3714a035ae043cdc678cd1d0579df5e3428f235eb08acc64dcdc170bb14d191"
state=torch.load(file,map_location="cpu",weights_only=True)
model.load_state_dict({k.removeprefix("base."):v for k,v in state["model"].items()},strict=True)
model.eval().to(device)
del state
rows=list(csv.DictReader((exp/"Data_Split_Overlap_Audit.csv").open()))
data=repo/"recovery_assets/restored/data/splits"
by_split={split:list(csv.DictReader((data/f"{split}.csv").open())) for split in ("train","val")}
out=exp/"pilot/lm"
out.mkdir(exist_ok=True)
def sample(role,n):
    eligible=sorted((x for x in rows if x["role"]==role and 3<=int(x["atoms"])<=18),
                    key=lambda x:hashlib.sha256(("lm446-"+x["raw_sha256"]).encode()).hexdigest())
    selected={}
    for x in eligible:
        selected.setdefault(x["composition"],x)
        if len(selected)==n:
            break
    return list(selected.values())

def gather(meta):
    record=by_split[meta["split"]][int(meta["index"])]
    words=record["SLICES"].strip().split()
    if len(words)>415 or any(x not in g.stoi for x in words):
        return None
    i_edge=next(i for i,w in enumerate(words) if w.isascii() and w.isdecimal())
    seq=[g.stoi[">"]]+[g.stoi[w] for w in words]
    labels=seq[1:]+[g.stoi["<"]]
    stage=Prefix(g)
    candidates=[]
    for ix, target in enumerate(labels):
        legal=masks.allowed_ids(stage,415-ix)
        if ix>i_edge and target in legal and stage.phase in ("edge","image","second"):
            candidates.append((ix,target,legal,phases[stage.phase],stage.n,stage.coverage_bits.bit_count()))
        stage.append(g.itos[target])
    if len(candidates)<6:
        return None
    chosen=np.unique(np.linspace(0,len(candidates)-1,30).astype(int))
    ix,target,sets,phase,n,covered=zip(*(candidates[i] for i in chosen))
    legal=np.zeros((len(ix),183),bool)
    for j,ids in enumerate(sets):
        legal[j,list(ids)]=True
    factor=float(record["formation_energy_per_atom"])
    system=systems.index(record["crystal_system"].lower())
    args=(torch.tensor([seq],device=device),torch.tensor([[factor]],device=device,dtype=torch.float32),
          torch.eye(7,device=device)[[system]])
    dst=[]
    handle=model.ln_f.register_forward_hook(lambda _m,_i,o:dst.append(o[0,1:,:]))
    try:
        with torch.inference_mode():
            logits=model(args[0],prop=args[1],sym=args[2])[0][0,list(ix),:]
            features=dst[-1][list(ix),:]
            weak=model(args[0],prop=torch.tensor([[-1.5]],device=device),sym=args[2])[0][0,list(ix),:]
    finally:
        handle.remove()
    attrs=np.array([[factor,n0/18.,c/n0,i/415.,system/6.] for i,n0,c in zip(ix,n,covered)],dtype=np.float32)
    density=(len(words)-i_edge)/(3*max(n))
    return dict(h=features.clone(),z=logits.clone(),weak=weak.clone(),target=torch.tensor(target,device=device),
                phase=torch.tensor(phase,device=device),a=torch.tensor(attrs,device=device),
                legal=torch.tensor(legal,device=device),composition=meta["composition"],
                group=int(max(n)>=8)+2*int(density>=5),classic_group=int(max(n)>=8),
                tape=meta["raw_sha256"])

torch.cuda.synchronize()
st,cp=perf_counter(),process_time()
train=[q for r in sample("training",160) if (q:=gather(r)) is not None]
dev=[q for r in sample("development",32) if (q:=gather(r)) is not None]
assert len(dev)>=16 and len(train)>=80
torch.cuda.synchronize()
shared=perf_counter()-st
cpu_shared=process_time()-cp

def combine(b):
    return {k:torch.cat([r[k] for r in b]) for k in ("h","target","phase","legal","a","z","weak")}
db,dt=combine(train),combine(dev)
data_sha={k:[r["tape"] for r in v] for k,v in (("training",train),("development",dev))}
(out/"cohort_sha.json").write_text(json.dumps(data_sha,indent=2)+"\n")
indices=np.cumsum([0]+[len(r["phase"]) for r in dev])
stats=[]
detail=[]
def restrict(z, legal):
    return z.masked_fill(~legal,-10000.)
def record(method,arm,z,elapsed,cpu,param=0,state=None):
    z=restrict(z,dt["legal"])
    d=F.cross_entropy(z,dt["target"],reduction="none").detach().cpu().numpy()
    if not np.isfinite(d).all():
        raise FloatingPointError(f"{method}/{arm} produced non-finite loss")
    acc=z.argmax(-1).eq(dt["target"]).float().detach().cpu().numpy()
    means=[]
    for ix,r in enumerate(dev):
        sl=slice(indices[ix],indices[ix+1])
        means.append(float(d[sl].mean()))
        detail.append(dict(method=method,arm=arm,composition=r["composition"],topology_group=r["group"],
                           n=len(d[sl]),nll=means[-1],accuracy=float(acc[sl].mean())))
    stats.append(dict(method=method,arm=arm,compositions=len(dev),ntokens=len(d),mean_composition_nll=float(np.mean(means)),
                      accuracy=float(acc.mean()),wall_s=elapsed,cpu_core_s=cpu,trainable_params=param,
                      peak_bytes=torch.cuda.max_memory_allocated(),cohort="development"))
    if state is not None:
        ck=exp/"methods"/method/"checkpoints"/f"{arm}.pt"
        torch.save({k:v.detach().cpu() for k,v in state.items()},ck)
    print(stats[-1],flush=True)

def begin():
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    return perf_counter(),process_time()
def elapsed(st):
    torch.cuda.synchronize()
    return perf_counter()-st[0],process_time()-st[1]

record("A0","frozen_c2",dt["z"],0.,0.)
train_keys=F.normalize(db["h"],dim=1)
dev_keys=F.normalize(dt["h"],dim=1)
for topology in (False,True):
    t=begin()
    pieces=[]
    for start in range(0,dev_keys.shape[0],128):
        ii=slice(start,start+128)
        d=1.-dev_keys[ii]@train_keys.T
        if topology:
            diff=dt["a"][ii,None,:]-db["a"][None,:,:]
            d=d+0.2*diff.square().sum(-1)+0.7*(dt["phase"][ii,None]!=db["phase"][None,:])
        dist,ind=torch.topk(d,16,largest=False)
        q=torch.zeros_like(dt["z"][ii]).scatter_add(1,db["target"][ind],torch.softmax(-dist/.12,dim=-1))
        q=q*dt["legal"][ii]
        denom=q.sum(-1,keepdim=True)
        lm=torch.softmax(restrict(dt["z"][ii],dt["legal"][ii]),dim=-1)
        q=torch.where(denom>0,q/denom.clamp_min(1e-12),lm)
        pieces.append(torch.log((0.85*lm+0.15*q).clamp_min(1e-24)))
    record("N01","topology_knn" if topology else "ordinary_knn",torch.cat(pieces),*elapsed(t))

for arm,w in (("fixed_weak_attr",1.25),("stage_weak_attr",torch.where(dt["phase"]==4,1.3,1.05)[:,None])):
    t=begin()
    z=dt["weak"]+w*(dt["z"]-dt["weak"])
    record("N04",arm,z,*elapsed(t))
for arm,by_phase in (("global_prior",False),("phase_prior",True)):
    t=begin()
    n=torch.ones((5,183),device=device)
    n.view(-1).scatter_add_(0,db["phase"]*183+db["target"],torch.ones_like(db["target"],dtype=torch.float32))
    prior=(n/n.sum(-1,keepdim=True))[dt["phase"]] if by_phase else n.sum(0)/n.sum()
    z=dt["z"]-.10*torch.log(prior)
    record("N06",arm,z,*elapsed(t))

class Adapter(nn.Module):
    def __init__(self,arm):
        super().__init__()
        self.arm=arm
        if arm in ("film","stage_film"):
            self.f=nn.Sequential(nn.Linear(10,12),nn.Tanh(),nn.Linear(12,1024))
            nn.init.zeros_(self.f[-1].weight)
            nn.init.zeros_(self.f[-1].bias)
        else:
            self.down=nn.Linear(512,16,bias=False)
            self.up=nn.Linear(16,512,bias=False)
            self.gate=nn.Linear(5,16,bias=False)
            nn.init.zeros_(self.up.weight)
            nn.init.zeros_(self.gate.weight)

    def forward(self,b,drop=False):
        x=b["h"]
        if drop:
            x=F.dropout(x,p=.15)
        if self.arm in ("film","stage_film"):
            oh=F.one_hot(b["phase"],5).float()
            if self.arm=="film":
                oh=torch.ones_like(oh)/5
            gamma, shift=self.f(torch.cat((b["a"],oh),dim=-1)).chunk(2,-1)
            x=x*(1.+gamma)+shift
        else:
            h=self.down(x)
            if self.arm=="dynamic_lora":
                h=h*(1.+torch.tanh(self.gate(b["a"])))
            if self.arm=="adapter":
                h=F.gelu(h)
            x=x+self.up(h)
        return model.head(x)

experiments={"N02":["equal_mle","adapter","film","stage_film"],
             "N03":["static_lora","dynamic_lora"],
             "N05":["static_weight","group_dro","topology_dro"],
             "N07":["two_dropout_mle","rdrop_all","rdrop_legal"]}
# Identical conditional features, minibatches and number of trainable steps.
model.requires_grad_(False)
rng=np.random.default_rng(446)
batches=[list(rng.integers(0,len(train),size=8)) for _ in range(40)]
for method,arms in experiments.items():
    for arm in arms:
        torch.manual_seed(446)
        t=begin()
        net=Adapter(arm).to(device)
        optimizer=torch.optim.AdamW(net.parameters(),lr=4e-4,weight_decay=0.005)
        log_weights=torch.zeros(4,device=device)
        for batch in batches:
            group=[train[i] for i in batch]
            b=combine(group)
            z=net(b,drop=method=="N07")
            logits=restrict(z,b["legal"])
            loss=F.cross_entropy(logits,b["target"],reduction="none")
            if method=="N05":
                item=0
                groups={i:[] for i in range(4)}
                for r in group:
                    n=len(r["target"])
                    groups[r["classic_group"] if arm=="group_dro" else r["group"]].append(loss[item:item+n].mean())
                    item+=n
                present=[k for k,l in groups.items() if l]
                losses=torch.stack([torch.stack(groups[k]).mean() for k in present])
                if arm!="static_weight":
                    log_weights[present]+=0.20*losses.detach()
                loss=(log_weights[present].softmax(0)*losses).sum()
            else:
                loss=loss.mean()
            if method=="N07":
                z2=net(b,drop=True)
                loss=.5*(loss+F.cross_entropy(restrict(z2,b["legal"]),b["target"]))
                if arm!="two_dropout_mle":
                    z1,z2=(logits,restrict(z2,b["legal"])) if arm=="rdrop_legal" else (z,z2)
                    v1,v2=F.log_softmax(z1,dim=-1),F.log_softmax(z2,dim=-1)
                    loss=loss+.25*((v1.exp()*(v1-v2)).sum(-1)+(v2.exp()*(v2-v1)).sum(-1)).mean()
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
        pred=net(dt).detach()
        record(method,arm,pred,*elapsed(t),sum(p.numel() for p in net.parameters()),net.state_dict())

for name,result in (("summary",stats),("composition_metrics",detail)):
    with (out/f"{name}.csv").open("w") as f:
        writer=csv.DictWriter(f,list(result[0]))
        writer.writeheader()
        writer.writerows(result)
(out/"shared_cost.json").write_text(json.dumps(dict(gpu_wall_s=shared,cpu_core_s=cpu_shared,train_compositions=len(train),
        dev_compositions=len(dev),train_tokens=len(db["target"]),training_steps=40,weak_property=-1.5),indent=2)+"\n")
