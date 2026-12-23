"""Small matched offline DPO and reward-weighted RFT, with frozen C2/MatterGPT."""
import ast
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter
import json

import numpy as np
import torch
from torch import nn

from shared import DATA,ROOT,arm,dump,read,load_gzip,csv_read,csv_write,sha,textsha
from generation import build,part,RUN,side_vector,tensor_inputs
from mask30 import Masks,Prefix

BETA=.05
STEPS=600
RANK=12
DPO=("QualityDPO","DiversityDPO","ShuffledContextDPO","SetDPO","SetWeightedDPO")
RFT=("OfflineMLE","IndividualRFT","SharedRFT","MarginalRFT","DiversityRFT")


class LogitAdapter(nn.Module):
    def __init__(self,mode):
        super().__init__()
        self.mode=mode
        self.project=nn.Linear(183,RANK)
        self.context=nn.Linear(16,RANK,bias=False)
        self.head=nn.Linear(RANK,183)
        nn.init.zeros_(self.head.weight)
        nn.init.zeros_(self.head.bias)

    def forward(self,z,c):
        valid=torch.isfinite(z)
        vis=z.masked_fill(~valid,0.)
        h=self.project((vis/8).clamp(-4,4))
        if c.ndim<h.ndim:c=c.unsqueeze(-2)
        new=z+.5*self.head((h+self.context(c)).tanh()).tanh()
        return new.masked_fill(~valid,-torch.inf)


def label_options():
    pool=load_gzip(DATA/"authenticated_pools.jsonl.gz")
    by={r["pool_id"]:r for r in pool}
    prefs=csv_read(arm(409)/"candidate_context_preferences.csv")
    # Balance capacity by composition, never use the Discovery graph identities in fine-tuning.
    dp=[]
    for fold,cap in (("train",128),("calibration",40)):
        p=[r for r in prefs if r["fold"]==fold]
        good=defaultdict(list)
        for r in p:good[r["group"]].append(r)
        count=0
        for t in range(12):
            for k,x in sorted(good.items(),key=lambda v:textsha("P139.pref.group|"+v[0])):
                x.sort(key=lambda r:textsha("P139.pref|"+r["pool_id"]+r["chosen"]+r["rejected"]+r["existing_set"]))
                if len(x)<=t or count>=cap:continue
                r=x[t]
                dp.append(r)
                count+=1
    all_rft=csv_read(arm(410)/"pool_counterfactual_credits.csv")
    rf=[]
    for fold,cap in (("train",32),("calibration",8)):
        p=[r for r in all_rft if r["fold"]==fold]
        p.sort(key=lambda r:textsha("P139.rft.v1/"+r["pool_id"]))
        visit=set()
        for z in p:
            if len(visit)>=cap:break
            if z["composition"] in visit:continue
            visit.add(z["composition"]);rf.append(z)
    return dp,rf,by


def example(p,r):
    return dict(r,cond={"formation_energy_per_atom":r["target"]},target_system=r["system"],
                prompt_len=len(r["prompt"]),pool_id=p["pool_id"])


def collect(dp,rf,by):
    examples={}
    for r in dp:
        p=by[r["pool_id"]]
        for a in p["rows"]:
            if a["id"] in (r["chosen"],r["rejected"]):
                examples.setdefault(a["id"],example(p,a))
    for r in rf:
        p=by[r["pool_id"]]
        for a in p["rows"]:
            if a["valid"]:examples.setdefault(a["id"],example(p,a))
    return examples


def build_teacher(examples):
    torch.set_num_threads(1)
    model,g,config,source=build()
    mask=Masks(g)
    eos=g.stoi["<"]
    bos=g.stoi[">"]
    lookup={}
    rejected=[]
    rs=sorted(examples.values(),key=lambda r:(r["raw_logical_tokens"],r["id"]))
    begin=perf_counter()
    for start in range(0,len(rs),8):
        raw=rs[start:start+8]
        kept=[]
        for r in raw:
            tokens=list(r["slices_tokens"])
            if eos in tokens:
                ids=tokens[:tokens.index(eos)+1]
            else:
                rejected.append((r["id"],"missing_eos"));continue
            if not (len(ids)>r["prompt_len"] and len(ids)<=415):
                rejected.append((r["id"],"bad_length"));continue
            state=Prefix(g)
            lo=[]
            for j,k in enumerate(ids):
                group=mask.allowed_ids(state,415-j)
                if k not in group:break
                if j>=r["prompt_len"]:lo.append(group)
                state.append(g.itos[k])
            else:
                kept.append((r,ids,lo));continue
            rejected.append((r["id"],"token_outside_C2"))
        if not kept:continue
        W=max(len(l) for _,l,_ in kept)
        t=torch.tensor([[bos,*a[:-1]]+[eos]*(W-len(a)) for _,a,_ in kept])
        inputs=[dict(condition=r["cond"],target_system=r["target_system"]) for r,_,_ in kept]
        energy,sym=tensor_inputs(inputs,g,"cpu")
        with torch.inference_mode():
            values=model(t,prop=energy,sym=sym)[0].detach()
        for j,(r,ids,lo) in enumerate(kept):
            suffix=len(lo)
            z=values[j,r["prompt_len"]:r["prompt_len"]+suffix].clone()/.9
            m=torch.zeros_like(z,dtype=torch.bool)
            for ix,k in enumerate(lo):m[ix,list(k)]=True
            y=torch.tensor(ids[r["prompt_len"]:])
            assert m[range(len(y)),y].all()
            z=z.masked_fill(~m,-torch.inf)
            ref=float(z.log_softmax(-1).gather(1,y[:,None]).sum())
            lookup[r["id"]]=dict(z=z,y=y,ref=ref,n=len(y))
    assert len(lookup)>=100
    torch.save(lookup,DATA/"teacher_legal_logits.pt")
    dump(DATA/"teacher_receipt.json",dict(weight_sha=source["sha256"],n=len(lookup),rejected=rejected,
         dtype="float32",C2_source_sha=config.c2_source_sha256,wall_s=perf_counter()-begin,
         action_support="same legal set for learned and reference; no top-k truncation in offline objective"))
    return lookup


def rows_for(dp,rf,by,cached):
    prefs=[]
    for r in dp:
        p=by[r["pool_id"]]
        ids=[x["id"] for x in p["rows"]]
        a,b=r["chosen"],r["rejected"]
        if a not in cached or b not in cached:continue
        j,k=ids.index(a),ids.index(b)
        q=(p["rows"][j]["score"]>=p["rows"][k]["score"])
        db=(np.mean(p["distance"][j])>=np.mean(p["distance"][k]))
        history=[p["rows"][ids.index(w)]["slices"] for w in ast.literal_eval(r["existing_set"])]
        prefs.append((a,b,q,db,side_vector(history),abs(float(r["e3_marginal_difference"])),r["fold"]))
    rp=[]
    for r in rf:
        p=by[r["pool_id"]]
        raw=[json.loads(r[x]) if r[x].startswith("[") else ast.literal_eval(r[x]) for x in ("independent_quality","leave_one_out")]
        for j,a in enumerate(p["rows"]):
            if a["id"] in cached:
                frequency=sum(z["valid"] and z["e3"]==a["e3"] for z in p["rows"]) if a["e3"] is not None else 1
                rp.append((a["id"],raw[0][j],float(r["shared_reward"]),raw[1][j],raw[0][j]/max(1,frequency),r["fold"]))
    return prefs,rp


def batch_logits(model,ids,features,cached):
    rows=[cached[x] for x in ids]
    n=max(r["n"] for r in rows)
    w=torch.zeros((len(ids),n,183))
    y=torch.zeros((len(ids),n),dtype=torch.long)
    keep=torch.zeros((len(ids),n))
    for j,r in enumerate(rows):
        w[j,:r["n"]]=r["z"]
        y[j,:r["n"]]=r["y"]
        keep[j,:r["n"]]=1
    c=torch.from_numpy(np.asarray(features,dtype=np.float32))
    g=model(w,c).log_softmax(-1).gather(-1,y[...,None]).squeeze(-1)*keep
    delta=g.sum(1)-torch.tensor([r["ref"] for r in rows])
    return delta,-g.sum(1)/keep.sum(1),int(keep.sum())


CACHED=None
PREF=None
REWARD=None


def fit_arm(mode):
    torch.set_num_threads(1)
    torch.manual_seed(13509)
    pick=np.random.default_rng(13509)
    model=LogitAdapter(mode)
    opt=torch.optim.AdamW(model.parameters(),lr=.0015,weight_decay=.01)
    dpo=mode in DPO
    source=PREF if dpo else REWARD
    x,y=([r for r in source if r[-1]==k] for k in ("train","calibration"))
    assert len(x)>32 and len(y)>8
    shuffle=np.random.default_rng(13519).permutation(len(x))
    shuffle_val=np.random.default_rng(13519).permutation(len(y))
    history=[]
    consumed=0
    begin=perf_counter()
    dest=arm(409 if dpo else 410)
    best=float("inf")
    def equation(data,indices,trial=False):
        rows=[data[i] for i in indices]
        if dpo:
            a,b,quality,dist,features,strength,fold=map(list,zip(*rows))
            zero=np.zeros((len(rows),16),np.float32)
            if mode=="ShuffledContextDPO":
                source_=shuffle_val if trial else shuffle
                features=[data[source_[i]][4] for i in indices]
            elif mode not in ("SetDPO","ShuffledContextDPO"):
                features=zero
            delta,_,n=batch_logits(model,a+b,np.concatenate((features,features)),CACHED)
            A,B=delta.chunk(2)
            choice=np.array(quality if mode=="QualityDPO" else dist if mode=="DiversityDPO" else [True]*len(a))
            sign=torch.from_numpy(np.where(choice,1.,-1.).astype(np.float32))
            margin=(A-B)*sign
            losses=nn.functional.softplus(-BETA*margin)
            if mode=="SetWeightedDPO":
                w=torch.tensor(strength,dtype=torch.float32).clamp_min(.25)
                losses=losses*w/w.mean()
            loss=losses.mean()
            return loss,n,float((margin>0).float().mean())
        ids=[r[0] for r in rows]
        _,ll,n=batch_logits(model,ids,np.zeros((len(ids),16),np.float32),CACHED)
        ix={"IndividualRFT":1,"SharedRFT":2,"MarginalRFT":3,"DiversityRFT":4}.get(mode)
        v=torch.tensor([r[ix] for r in rows],dtype=torch.float32) if ix is not None else torch.ones(len(ids))
        if ix is not None:v=(.15+v)/(v.mean()+.15)
        return (v*ll).mean(),n,None
    for step in range(1,STEPS+1):
        indices=pick.integers(len(x),size=8)
        l,n,_=equation(x,indices)
        consumed+=n
        opt.zero_grad(set_to_none=True)
        l.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
        opt.step()
        if step in (100,300,600):
            with torch.no_grad():
                v,n,acc=equation(y,np.arange(len(y)),True)
            history.append(dict(arm=mode,step=step,train_loss=l.item(),calibration_loss=v.item(),
                                calibration_preference_accuracy=acc,tokens=consumed,
                                wall_s=perf_counter()-begin,train_units=len(x),calibration_units=len(y)))
            ck=dest/f"{mode}_{step}.pt"
            torch.save(model.state_dict(),ck)
            if v.item()<best:
                best=v.item()
                chosen=step
    w=dest/f"{mode}_{chosen}.pt"
    csv_write(dest/f"{mode}_curve.csv",history)
    dump(dest/f"{mode}_identity.json",dict(arm=mode,checkpoint=str(w),sha=sha(w),
         choice=chosen,training_wall_s=perf_counter()-begin,train_tokens=consumed,
         parameter_count=sum(x.numel() for x in model.parameters()),gpu_h=0))
    return mode,chosen


def sample(mode):
    s=read(RUN/"Frozen_requests.json")
    root=arm(409 if mode in DPO else 410)
    info=read(root/f"{mode}_identity.json")
    assert sha(info["checkpoint"])==info["sha"]
    m=LogitAdapter(mode)
    m.load_state_dict(torch.load(info["checkpoint"],weights_only=True,map_location="cpu"))
    # The adapter sees the set at deployment only if that input was used in its training.
    if mode not in ("SetDPO","ShuffledContextDPO"):
        nn.init.zeros_(m.context.weight)
    part(mode,s,RUN,adapter=m)


def main():
    global CACHED,PREF,REWARD
    for k in (409,410):
        assert read(arm(k)/"signal_diagnostic.json")["passed"]
    torch.set_num_threads(1)
    dp,rf,by=label_options()
    examples=collect(dp,rf,by)
    spec=DATA/"preference_train_input_ids.json"
    dump(spec,dict(pref=dp,rft=rf,teacher_candidates=sorted(examples)))
    CACHED=build_teacher(examples)
    PREF,REWARD=rows_for(dp,rf,by,CACHED)
    print("frozen teacher",len(CACHED),"preference pairs",len(PREF),"rft rows",len(REWARD),flush=True)
    with ProcessPoolExecutor(max_workers=6) as pool:
        print("completed fits",list(pool.map(fit_arm,DPO+RFT)),flush=True)
    with ProcessPoolExecutor(max_workers=6) as pool:
        list(pool.map(sample,DPO+RFT))
    print("finished offline DPO/RFT free generation",flush=True)


if __name__=="__main__":
    main()
