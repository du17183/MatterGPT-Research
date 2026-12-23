"""Matched compute EAML pilot on the certified rotation orbit."""
from collections import defaultdict
import math
from time import perf_counter

import numpy as np
import torch
from torch.nn import functional as F

import campaign
from common251 import *

ARMS=("E0","E1","E2","E3","E4","E5","E6","E7")
SEED=25101
TRAIN=D/"eaml"
N_UPDATES=192

def net_scores(net,seq,p):
    width=max(map(len,seq))
    x=torch.tensor([[ar.BOS,*s[:-1],*([ar.EOS]*(width-len(s)))] for s in seq])
    y=torch.tensor([[*s,*([-100]*(width-len(s)))] for s in seq])
    z=net_logits(net,x,p)
    loss=F.cross_entropy(z.transpose(1,2),y,reduction="none")
    return -loss.sum(-1),width

def batched(seq,indices,p,rng,arm):
    data=[seq[i] for i in indices]
    assert all(len(g)==3 for g in data)
    if arm=="E0":
        selected=[[s[0]] for s in data]
    elif arm=="E6":
        selected=[[s[0]]*3 for s in data]
    elif arm=="E1":
        selected=[[s[int(rng.integers(3))]]*3 for s in data]
    elif arm=="E4":
        selected=[[s[k] for k in rng.integers(3,size=3)] for s in data]
    else:
        selected=data
    x=[s for v in selected for s in v]
    pp=p[indices].repeat_interleave(len(selected[0]),dim=0)
    return x,pp

def loss_for(scores,arm):
    g=scores.reshape(-1,1 if arm=="E0" else 3)
    if arm=="E7":
        return -g.max(-1).values.mean()
    if arm=="E5":
        g=torch.stack((g[:,0],g[:,1].roll(1),g[:,2].roll(-1)),dim=-1)
    if arm in ("E3","E4","E5"):
        # E4 uses q=1/3 with K=3 draws, so the +log(3)-log(3) terms cancel.
        return -g.logsumexp(-1).mean()
    return -g.mean()

def prepare():
    lock()
    assert load(A/"eaml_gate.json")["go"]
    track=load(D/"eaml_orbits.json")
    seq={r["i"]:r["tokens"] for r in track if r["eligible"]}
    parts={k:[r["i"] for r in track if r["eligible"] and r["split"]==k] for k in ("Train","Validation")}
    p=torch.tensor(properties(np.load(LABELS)),dtype=torch.float32)
    return seq,parts,p

def get_schedule(seq,indices,steps,batchsize,salt):
    by=defaultdict(list)
    for i in indices:
        by[len(seq[i][0])//24].append(i)
    buckets=list(by.values())
    prob=np.array([len(g) for g in buckets]); prob=prob/prob.sum()
    rng=np.random.default_rng(salt)
    return [rng.choice(buckets[rng.choice(len(buckets),p=prob)],batchsize,replace=True).tolist() for s in range(steps)]

@torch.inference_mode()
def validate(model,seq,valid,p):
    z=[]
    for start in range(0,len(valid),8):
        ii=valid[start:start+8]
        x=[s for i in ii for s in seq[i]]
        score,_=net_scores(model,x,p[ii].repeat_interleave(3,0))
        z.append(score.reshape(-1,3).double().numpy())
    vv=np.concatenate(z)
    r=np.logaddexp.reduce(vv,axis=1)
    w=np.exp(vv-r[:,None])
    return dict(mean_finite_orbit_nll=-float(r.mean()), canonical_nll=-float(vv[:,0].mean()),
             mean_view_nll=-float(vv.mean()), ess_mean=float((1./(w*w).sum(1)).mean()),
             count=len(vv)),vv

def fit(net,arm,seq,p,schedule,L,opt,rng):
    statistics=[]
    for step,ii in enumerate(schedule,1):
        ss,p0=batched(seq,ii,p,rng,arm)
        scores,padded_width=net_scores(net,ss,p0)
        scaled=loss_for(scores,arm)/L
        assert torch.isfinite(scaled)
        opt.zero_grad(set_to_none=True)
        scaled.backward()
        norm=torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
        assert torch.isfinite(norm)
        opt.step()
        B=len(ss)
        w2=ar.CONFIG["n_embd"]
        # 2 FLOPs/multiplication plus addition, triple forward cost for training.
        # This is a predictable padded-shape estimate, not a CPU hardware counter.
        n=padded_width+1
        multiplier=2*3*B*(26*n*w2*w2+4*n*n*w2+n*w2*len(ar.rng_vocab))
        statistics.append(dict(step=step,scaled_loss=float(scaled.detach()),grad_norm=float(norm),
            exposure=sum(map(len,ss)),unique_structure_slots=len(ii),padded_width=padded_width,
            physical_model_rows=B,estimated_train_flops=int(multiplier)))
    return statistics

def smoke(seq,parts,p,L):
    dest=B/"smoke"
    dest.mkdir(exist_ok=True)
    all_results=[]
    for N in (32,128):
        ii=parts["Train"][:N]
        random=np.random.default_rng(SEED+N)
        model=ar.load(CP,"cpu")
        a,_=validate(model,seq,ii,p)
        ot=torch.optim.AdamW(model.parameters(),lr=5e-4)
        sc=get_schedule(seq,ii,64 if N==32 else 128,6,SEED+N)
        stats=fit(model.train(),"E3",seq,p,sc,L,ot,random)
        b,_=validate(model.eval(),seq,ii,p)
        passed=b["mean_finite_orbit_nll"]<.98*a["mean_finite_orbit_nll"]
        all_results.append(dict(N=N,start=a,end=b,passes=passed,updates=len(sc)))
        write_csv(dest/f"fit_{N}.csv",stats)
    dump(dest/"receipt.json",all_results)
    if not all(r["passes"] for r in all_results):
        raise RuntimeError("small sample training sanity did not pass")

def train():
    seq,parts,p=prepare()
    cfg_threads(4)
    started=perf_counter()
    average=float(np.mean([len(seq[i][0]) for i in parts["Train"]]))
    smoke(seq,parts,p,average)
    TRAIN.mkdir()
    out=TRAIN/"training"
    out.mkdir()
    frequency={}
    schedule=get_schedule(seq,parts["Train"],N_UPDATES,6,SEED)
    dump(B/"locked_training_schedule.json",schedule)
    panel=parts["Validation"]
    control,control_z=validate(ar.load(CP,"cpu"),seq,panel,p)
    np.save(out/"B1_log_p.npy",control_z)
    for arm in ARMS:
        torch.manual_seed(SEED)
        model=ar.load(CP,"cpu")
        rng=np.random.default_rng(SEED)
        begin=perf_counter()
        opt=torch.optim.AdamW(model.parameters(),lr=2e-4)
        stats=fit(model.train(),arm,seq,p,schedule,average,opt,rng)
        metric,z=validate(model.eval(),seq,panel,p)
        filename=out/f"{arm}.pt"
        stored=campaign.Predictor(arm,model)
        torch.save(stored.state_dict(),filename)
        write_csv(out/f"{arm}_learning.csv",stats)
        np.save(out/f"{arm}_log_p.npy",z)
        frequency[arm]=dict(steps=len(stats),tokens=sum(r["exposure"] for r in stats),
            structures_sampled=sum(len(r) for r in schedule),unique_structures=len({i for r in schedule for i in r}),
            train_flops=sum(r["estimated_train_flops"] for r in stats),
            params=sum(q.numel() for q in model.parameters()),seconds=perf_counter()-begin,
            held=metric,checkpoint_sha=sha(filename))
        print(arm,frequency[arm],flush=True)
    z={r["tokens"] for a,r in frequency.items() if a!="E0"}
    assert len(z)==1 and frequency["E0"]["tokens"]*3==z.pop()
    assert len({r["train_flops"] for arm,r in frequency.items() if arm!="E0"})==1
    dump(out/"receipt.json",dict(arms=frequency,baseline=control,device="CPU",seed=SEED,
         held_ids=panel,seconds=perf_counter()-started))

def gen_panel():
    l=np.load(LABELS)
    prop=properties(l)
    train=l["y"][l["Train"]]
    old=load(P225/"P225_shared_audit/Discovery_panel.json")
    candidates=rows(P225/"P225_shared_audit/Discovery_manifest.csv")
    comps={x["reduced_composition_identity"] for x in candidates if x["material_id"] in {r["id"] for r in old}}
    old_targets={tuple(np.round([r["e"],r["b"]],9)) for r in old}
    taken=[]
    quota={False:6,True:6}
    lo,hi=np.quantile(train,[.01,.99],axis=0)
    for r in sorted(candidates,key=lambda x:key("P252 new-target",x["material_id"])):
        i=int(r["index"])
        e,b=l["y"][i].tolist()
        cond=bool(b>.2)
        t=tuple(np.round([e,b],9))
        comp=r["reduced_composition_identity"]
        if comp in comps or t in old_targets or not quota[cond] or not (([e,b]>=lo)&([e,b]<=hi)).all():
            continue
        h=int(((abs(train[:,0]-e)<=.35)&(abs(train[:,1]-b)<=.50)).sum())
        if h<8:
            continue
        comps.add(comp);old_targets.add(t);quota[cond]-=1
        taken.append(dict(id=r["material_id"],comp=comp,e=e,b=b,support=h,cond=prop[i].tolist()))
        if len(taken)==12:
            break
    assert len(taken)==12
    dump(B/"P252_new_generation_targets.json",taken)
    return taken

def generate():
    lock()
    cfg_threads(4)
    campaign.DATA=TRAIN
    campaign.ARMS=("B1",*ARMS)
    panel=gen_panel()
    for arm in campaign.ARMS:
        campaign.generate(arm,panel)
    campaign.combine()

if __name__=="__main__":
    import sys
    {"train":train,"generate":generate}[sys.argv[1]]()
