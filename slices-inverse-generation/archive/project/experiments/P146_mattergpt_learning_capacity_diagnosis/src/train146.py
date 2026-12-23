"""Small-sample learning, broad MLE, and controlled historical T01 scaling."""
from collections import defaultdict
from contextlib import nullcontext
from pathlib import Path
from time import monotonic, time
import math
import os
import random
import sys
import types

import numpy as np
import torch
from torch.nn import functional as F

from p146 import *
import model141 as m141
from model141 import batch, native_dual, nll, rank_forward, sequence
import train141 as prior
from train141 import tape

PREREG = {
    "training_seed": 14142, "minibatch": 8,
    "lr": 1e-5, "warmup": 16,
    "grad_clip": 1., "weight_decay": .01,
    "conditional_gradient_phases":["header","atoms","second","image","edge","eos"],
    "rank_exposure_cap": 16,
}
D_ARMS=("T01_MLE","T01_NCE","T01_Fixed","T01_Continuous","T01_MLE_single")


def categories(name):
    if name.startswith("tok_emb"): return "embedding"
    if name.startswith(("prop_nn","sym_nn","type_emb")):return "condition"
    if ".attn." in name:return "attention"
    if ".mlp." in name:return "ffn"
    if name.startswith("head."):return "head"
    return "other"


def small_sets(rows):
    groups=defaultdict(list)
    for r in rows:
        groups[r["composition"]].append(r)
    chosen=[]
    for comp,items in sorted(groups.items(),key=lambda it:identity("P146-overfit|"+it[0])):
        if len(items)<2:continue
        candidates=[]
        for i,a in enumerate(items):
            for b in items[i+1:]:
                if a["system"]!=b["system"] or a["seq_sha"]==b["seq_sha"]:continue
                d=max(abs(a["prop"][0]-b["prop"][0])/.35,abs(a["prop"][1]-b["prop"][1])/.50)
                if d>=.5:candidates.append((d, a["id"], b["id"], a, b))
        if candidates:
            _d,_a,_b,a,b=max(candidates)
            chosen.extend([a|{"wrong":b["prop"],"pair_id":b["id"]},b|{"wrong":a["prop"],"pair_id":a["id"]}])
        if len(chosen)>=128:break
    assert len(chosen)==128,(len(chosen),"Same composition and crystal system support")
    return {32:chosen[:32],128:chosen}


@torch.inference_mode()
def assessment(model, rows, device, kind="C", train_mean=None):
    model.eval()
    counters=defaultdict(lambda:np.zeros(4,dtype=np.float64))
    for i in range(0,len(rows),8):
        rr=rows[i:i+8]
        x,y,c,s,*_=batch(rr,device)
        if kind=="B":
            prop={"correct":c,"mean":torch.tensor(train_mean,device=device,dtype=c.dtype).expand_as(c),
                  "shuffle":torch.tensor([r["shuffled"] for r in rr],device=device,dtype=c.dtype),
                  "remove":c,"wrong_same_composition_system":torch.tensor([r["wrong"] for r in rr],device=device,dtype=c.dtype)}
        elif kind=="D":
            prop={"correct":c,"mid":torch.tensor([r["mid"] for r in rr],device=device,dtype=c.dtype),
                  "far":torch.tensor([r["far"] for r in rr],device=device,dtype=c.dtype)}
        else:
            prop={"correct":c,"ablate_both":c*0+torch.tensor(train_mean,device=device,dtype=c.dtype),
                  "eform_shift":c+torch.tensor([.35,0.],device=device),
                  "gap_shift":c+torch.tensor([0.,.50],device=device)}
        scores={}
        for k,query in prop.items():
            hook=model.prop_nn.register_forward_hook(lambda _m,_i,z:torch.zeros_like(z)) if k=="remove" else None
            try:z=model(x,prop=query,sym=s)[0]
            finally:
                if hook:hook.remove()
            loss,nt=nll(z,y)
            ok=z.argmax(-1)==y
            mask=y.ne(-100)
            counters[k]+=torch.stack([loss.sum(),nt.sum(),(ok & mask).sum(),(ok|~mask).all(-1).sum()]).cpu().numpy()
            scores[k]=(-loss/nt).cpu().numpy()
        if kind=="D":
            a,b,d=(scores[k] for k in ("correct","mid","far"))
            counters["ranking"]+=np.array([(a>d).sum(),(a>b).sum(),((a>b)&(b>d)).sum(),len(a)])
    values=[]
    for k,(loss,tok,correct,exact) in counters.items():
        if k=="ranking":
            values.append(dict(condition=k,targets=int(exact),correct_vs_far=loss/exact,correct_vs_mid=tok/exact,strict_order=correct/exact))
        else:
            values.append(dict(condition=k,targets=len(rows),tokens=int(tok),token_nll=loss/tok,
                              token_accuracy=correct/tok,sequence_accuracy=exact/len(rows)))
    return values


def phase_gradients(m, rr, dev, n, step):
    m.eval()
    x,y,c,s,*_=batch(rr,dev)
    c.requires_grad_()
    z=m(x,prop=c,sym=s)[0].float()
    l=F.cross_entropy(z.flatten(0,1),y.flatten(),ignore_index=-100,reduction="none").reshape_as(y)
    roles=[m141.event_ids(sequence(r["seq"]))[0] for r in rr]
    p=m.prop_nn.weight
    pp=next(iter(m.blocks_1)).attn.proj.weight
    rows=[]
    for phase in PREREG["conditional_gradient_phases"]:
        mask=torch.zeros_like(y,dtype=torch.bool)
        for i,r in enumerate(roles):
            jj=([len(r)-1] if phase=="eos" else [j for j,k in enumerate(r[:-1]) if k==phase])
            mask[i,jj]=True
        if mask.any():
            cg,pg,bg=torch.autograd.grad(l[mask].mean(),(c,p,pp),retain_graph=True)
            rows.append(dict(overfit_n=n,step=step,phase=phase,count=int(mask.sum()),condition_e_norm=float(cg[:,0].norm()),
                condition_gap_norm=float(cg[:,1].norm()),property_proj_grad=float(pg.norm()),trunk_grad=float(bg.norm())))
    return rows


def one(guard,name,rows,validation,marks,kind,init,mean,budget=None,device="cuda",hold=None):
    guard.check()
    t0=monotonic()
    phase_start=t0
    out=DATA/"training"/name
    out.mkdir(parents=True)
    torch.manual_seed(PREREG["training_seed"])
    if device=="cuda":
        torch.cuda.manual_seed(PREREG["training_seed"])
    random.seed(PREREG["training_seed"])
    model=native_dual(init,device)
    opt=torch.optim.AdamW(model.parameters(),lr=PREREG["lr"],betas=(.9,.95),weight_decay=PREREG["weight_decay"])
    target_marks=set(marks)
    itr=tape(len(rows),max(marks),8,PREREG["training_seed"])
    np.save(out/"sample_indices.npy",itr,allow_pickle=False)
    table(out/"training_ids.csv",[dict(id=r["id"],cif_sha=r["cif_sha"],composition=r["composition"],seq_sha=r["seq_sha"]) for r in rows])
    stats=[]; grad=[]
    actual=nominal=seen=steps=0
    first=assessment(model,validation,device,kind,mean)
    stats.extend(x|{"arm":name,"step":0,"fold":"train" if kind=="B" else "validation","tokens_total":0} for x in first)
    if kind=="B":
        grad+=phase_gradients(model,validation[:4],device,len(rows),0)
    if kind=="D":
        stats.extend(x|{"arm":name,"step":0,"fold":"calibration","tokens_total":0} for x in assessment(model,hold,device,"D",mean))
    allowed_steps = set(marks)
    best_nll=float("inf")
    stale=0
    with (out/"updates.jsonl").open("x",buffering=1) as f:
        for step,idx in enumerate(itr,1):
            guard.check()
            rr=[rows[j] for j in idx]
            for pg in opt.param_groups:pg["lr"]=PREREG["lr"]*min(1.,step/PREREG["warmup"])
            model.train()
            opt.zero_grad(set_to_none=True)
            a=monotonic()
            with torch.autocast("cuda",torch.bfloat16) if device=="cuda" else nullcontext():
                if kind=="D" and name!="T01_MLE_single":
                    loss,s=rank_forward(model,rr,device,name)
                else:
                    x,y,c,h,*_=batch(rr,device)
                    z=model(x,prop=c,sym=h)[0]
                    v,nt=nll(z,y)
                    loss=(v/nt).mean() if kind=="D" else v.sum()/nt.sum()
                    s=dict(tokens=int(nt.sum()),nominal_positions=x.numel(),main_nll=float(loss.detach()))
            loss.backward()
            rawgrad=float(torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True))
            propgrad=float(model.prop_nn.weight.grad.norm())
            egrad,ggrad=model.prop_nn.weight.grad.norm(dim=0).tolist()
            opt.step()
            actual+=s["tokens"];nominal+=s["nominal_positions"];seen+=len(rr);steps=step
            j=dict(step=step,tokens_total=actual,padded_forward_tokens=nominal,seen=seen,loss=float(loss.detach()),forward=step,backward=step,
                   gradient_norm=rawgrad,property_gradient=propgrad,e_column_grad=egrad,g_column_grad=ggrad,seconds=monotonic()-a,**s)
            import json
            f.write(json.dumps(j,allow_nan=False)+"\n")
            if step in allowed_steps:
                vv=assessment(model,validation,device,kind,mean)
                stats.extend(x|{"arm":name,"step":step,"fold":"train" if kind=="B" else "validation","tokens_total":actual} for x in vv)
                if kind=="D":
                    stats.extend(x|{"arm":name,"step":step,"fold":"calibration","tokens_total":actual} for x in assessment(model,hold,device,"D",mean))
                print(name,step,actual,round(vv[0]["token_nll"],4),round(monotonic()-t0,2),flush=True)
                if kind=="B":
                    grad+=phase_gradients(model,validation[:4],device,len(rows),step)
                old_nll=best_nll
                best_nll=min(best_nll,vv[0]["token_nll"])
                stale=stale+1 if vv[0]["token_nll"]>=old_nll-.002 else 0
                terminal=step==max(marks) or (kind=="B" and step>=128 and vv[0]["token_nll"]<.4 and vv[0]["token_nll"]<=.5*first[0]["token_nll"]) or (kind=="C" and step>=2048 and stale>=2)
                if kind=="C" or kind=="D" or terminal:
                    parent=out/f"step_{step:05d}.pt"
                    tmp=parent.with_suffix(".partial")
                    torch.save(dict(model=model.state_dict(),step=step,arm=name,init_sha256=init["sha256"],seed=14142),tmp)
                    tmp.rename(parent)
                    ksha=sha(parent)
                    for row in stats:
                        if row["step"]==step:row.update(checkpoint=parent,checkpoint_sha256=ksha)
                if terminal:break
    table(out/"validation.csv",stats)
    if grad:table(out/"conditions_gradient_by_phase.csv",grad)
    save(out/"receipt.json",dict(arm=name,kind=kind,device=device,steps=steps,logical_forward=steps,backward=steps,tokens=actual,nominal_positions=nominal,
         samples=seen,cohort=len(rows),epochs=seen/len(rows),time_s=monotonic()-t0,train_loop_s=monotonic()-phase_start,
         scope_budget=budget,init_sha256=init["sha256"],train_seed=14142,precision="BF16 autocast, FP32 parameters/AdamW" if device=="cuda" else "FP32"))
    del model,opt
    return stats


def load_inputs():
    rows=authentic()
    training=ordered([r for r in rows if r["split"]=="Train"],"P146 training")
    validation=ordered([r for r in rows if r["split"]=="Validation"],"P146 sufficient MLE validation")[:128]
    mean=np.mean([r["prop"] for r in training],axis=0).tolist()
    assert not {r["composition"] for r in training}&{r["composition"] for r in validation}
    return rows,training,validation,mean


def main(lease):
    prior.ROOT=ROOT
    guard=prior.GpuGuard(lease,allow_own=False)
    assert not guard.lk["idle_resident_pids"]
    assert str(torch.cuda.get_device_properties(0).uuid) in (guard.uuid,guard.uuid.removeprefix("GPU-"))
    assert torch.cuda.device_count()==1
    torch.set_num_threads(1)
    rows,training,validation,mean=load_inputs()
    cases=small_sets(training)
    for n, rr in cases.items():
        for j,r in enumerate(rr):r["shuffled"]=rr[(j+5)%len(rr)]["prop"]
        save(MAN/f"memorization_{n}.json",rr)
        one(guard,"B"+str(n),rr,rr,[16,32,64,128,256,512,768],"B",INIT,mean)
    cv=one(guard,"C_MLE",training,validation,[128,384,512,1000,1536,2048,3000,4000,5000],"C",INIT,mean)
    q=rank_data(rows)
    by={key:ordered([r for r in q if r["split"]==key],"P146rank") for key in ("Train","Validation","Calibration")}
    for k in D_ARMS:
        cap=math.floor(16*len(by["Train"])/8)
        marks=[128,256,384,512,cap] if k!="T01_MLE_single" else [384,cap]
        one(guard,k,by["Train"],by["Validation"],marks,"D",INIT,mean,hold=by["Calibration"])
    save(MAN/"training_done.json",dict(wall_lease_s=time()-guard.start,status="ALL_REQUESTED_ARMS_RAN",old_init=INIT["sha256"]))


if __name__=="__main__":main(sys.argv[1])
