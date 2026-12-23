"""CPU fitter, fixed-budget checkpoints, and common paired endpoint evaluator."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import perf_counter
import inspect
import itertools
import json
import os

import numpy as np
from scipy.linalg import eigvalsh
from scipy.stats import spearmanr
import torch

from common import HOME, SEED, dump, journal, append, read_csv, receipt, rng_key, write_csv
from evaluate125 import endpoint, panel_stats
from train125 import rms, spd_error, LinearFlops
from network import Spec, GeometryNet, subset, float_pack, cell_chart, orient, Attention, wrap
from targets import objective, build_pretext, gated, quantized, risk

TICKS=(250,500,600,1000,1250,2000,2500,3500,4000,4500,5000,7000,10000)
BATCH=12
DATASETS={}
RAW={}
CODES={}
FRACTIONS={}


def level(rows, start):
    print(start, {k:len(v) for k,v in rows.items()}, flush=True)


def init_data():
    global RAW, DATASETS, FRACTIONS
    rows=journal(HOME/"data/B_pairs.jsonl")
    RAW={k:sorted((r for r in rows if r["fold"]==k),key=lambda r:r["id"]) for k in ("train","validation","discovery")}
    DATASETS={k:float_pack(v) for k,v in RAW.items()}
    indices=sorted(range(len(RAW["train"])),key=lambda i:rng_key("P128.low_resource/"+RAW["train"][i]["e2"]))
    FRACTIONS={f: np.array(indices[:max(1,round(f*len(indices)))]) for f in (.10,.25,.50,1.)}
    level(RAW,"TRAINING DATA")


def load_pretrain():
    DATASETS["pretrain"]=float_pack(journal(HOME/"data/A_train.jsonl"))


def output_prediction(model,b,dtype,codes,oracle=False):
    o=model(b)
    f,c=o.f,o.c
    if dtype in ("gate","gate_random","gate_oracle"):
        if dtype=="gate_oracle":
            keep=b["mask"]
            old=wrap(b["f"]-b["y"]).square().mean(-1)
            new=wrap(f-b["y"]).square().mean(-1)
            g=(old-new).masked_fill(~keep,-1e6)
            rank=g.argsort(descending=True).argsort()
            ok=(rank<(.25*keep.sum(-1)).ceil()[:,None])&(g>0)&keep
            f=b["f"]+ok[...,None]*(f-b["f"])
        else:
            f,_=gated(model,o,b,False,random=dtype=="gate_random")
    if dtype=="quant":
        f,c,_=quantized(model,o,b,codes)
    h=orient(c,b["h"],cell_chart(b["h"]))
    sig,_=risk(model,o,b)
    atom_sig=(sig*b["mask"]).sum(1)/b["mask"].sum(1)
    return o,f,h,atom_sig


def predict(model, split, codes=None, dtype=None, keep_path=False):
    model.eval()
    rows=RAW[split]
    data=DATASETS[split]
    dtype=dtype or model.spec.loss_mode
    output=[]
    for idx in range(0,len(rows),BATCH):
        ids=slice(idx,min(idx+BATCH,len(rows)))
        starts=perf_counter()
        with torch.inference_mode():
            b=subset(data,ids)
            o,f,h,u=output_prediction(model,b,dtype,codes)
            f,h,u=f.numpy(),h.numpy(),u.numpy()
        elapsed=(perf_counter()-starts)/len(f)
        for j,row in enumerate(rows[ids]):
            n=len(row["symbols"])
            r=dict(id=row["id"],F=f[j,:n].tolist(),H=h[j].tolist(),model_s=elapsed,
                   uncertainty=float(u[j]),active_atoms=n)
            if keep_path:
                r["path"]=[dict(F=a[j,:n].tolist(),H=orient(ch,b["h"],cell_chart(b["h"]))[j].tolist())
                           for a,ch in o.series]
            output.append(r)
    return output


def score(preds, split):
    n=len(preds)
    a,z,legs=0.,0.,0
    for p,r in zip(preds,RAW[split],strict=True):
        f,h=np.asarray(p["F"]),np.asarray(p["H"])
        a+=rms(f,np.asarray(r["Y"]))
        z+=spd_error(h,np.asarray(r["HY"]))
        legs+=int(np.linalg.det(h)>0 and np.linalg.cond(h)<=100)
    return a/n,z/n,legs


def select_arms(path):
    return {r["arm"]:r for r in read_csv(path/"cost.csv")}


def inspect_budget(model,meter):
    f,b=meter.take()
    attn=0
    for x in model.modules():
        if isinstance(x,Attention):
            attn+=x.fwd_arithmetic
            x.fwd_arithmetic=0
    return f+b+3*attn


def start_algorithm(task):
    dest,name,spec,base_kind,warm=task
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(SEED)
    path=dest/name
    path.mkdir()
    start=perf_counter()
    model=GeometryNet(spec)
    codes=CODES.get(spec.pretext) if spec.loss_mode=="quant" else None
    init=receipt_of_parameters(model)
    pre_secs=0.
    pre_flops=0
    eye=LinearFlops(model)
    opt=torch.optim.AdamW(model.parameters(),lr=.0015,weight_decay=.01)
    if warm is not None:
        check=Path(warm)
        if check.parent.name != "shared":
            raise ValueError("unexpected warm start")
        model.load_state_dict(torch.load(check,map_location="cpu",weights_only=True))
    history=[]
    if spec.pre_steps:
        t=perf_counter()
        batch_rng = np.random.default_rng(SEED+1)
        mask_rng = torch.Generator().manual_seed(SEED+2)
        for step in range(1,spec.pre_steps+1):
            b=subset(DATASETS["pretrain"],batch_rng.integers(len(DATASETS["pretrain"]["z"]),size=BATCH))
            opt.zero_grad(set_to_none=True)
            loss=build_pretext(model,b,mask_rng,spec.pretext)
            if not torch.isfinite(loss):
                raise ValueError("nonfinite pretext")
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
            opt.step()
            pre_flops+=inspect_budget(model,eye)
            if step in (600,2000,spec.pre_steps):
                history.append(dict(stage="pretrain", step=step,loss=float(loss.detach()), flops=pre_flops,
                                    samples=step*BATCH,wall_s=perf_counter()-start))
        pre_secs=perf_counter()-t
        torch.save(model.state_dict(),path/"pretrain.pt")
        opt=torch.optim.AdamW(model.parameters(),lr=.0015,weight_decay=.01)
    tr=DATASETS["train"]
    ticks=[s for s in TICKS if s<=spec.update_limit]
    ids=FRACTIONS[spec.fraction]
    fit_rng=np.random.default_rng(SEED)
    order=fit_rng.choice(ids,size=(spec.update_limit,BATCH),replace=True)
    best=(float("inf"),0)
    estimate=0
    seen=0
    avg_loss=0.
    t=perf_counter()
    for step,batch_ids in enumerate(order,1):
        model.train()
        b=subset(tr,batch_ids)
        opt.zero_grad(set_to_none=True)
        out=model(b)
        obj=objective(model,out,b,codes)
        if not torch.isfinite(obj):
            raise ValueError(f"nonfinite {name} {step}")
        obj.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
        opt.step()
        estimate+=inspect_budget(model,eye)
        avg_loss+=float(obj.detach())
        seen+=1
        if step not in ticks:
            continue
        val=predict(model,"validation",codes)
        a,g,finite=score(val,"validation")
        select=a+.2*g
        history.append(dict(stage="supervised", step=step,loss=avg_loss/seen, validation_rms=a,validation_cell=g,
                            validation_score=select,n_valid=finite,flops=estimate+pre_flops,samples=step*BATCH,
                            wall_s=perf_counter()-start))
        torch.save(model.state_dict(),path/f"step{step}.pt")
        if select<best[0]:
            best=(select,step)
        inspect_budget(model,eye)
        seen=0
        avg_loss=0.
        if step in (600,2000,5000,spec.update_limit):
            print(dest.name,name,step,round(select,6),round(perf_counter()-start,1),flush=True)
    eye.close()
    record=dict(arm=name, params=sum(p.numel() for p in model.parameters()), init_sha=init, fraction=spec.fraction,
                pretraining_s=pre_secs, supervised_s=perf_counter()-t, pre_steps=spec.pre_steps, finished_steps=spec.update_limit,
                flops=estimate+pre_flops, final_ckpt=best[1], checkpoint_sha=receipt(path/f"step{best[1]}.pt"),
                status="RAN",gpu_h=0,kind=base_kind)
    write_csv(path/"curve.csv",history)
    dump(path/"cost.json",record)
    return record


def receipt_of_parameters(model):
    from common import digest
    return digest(b"".join(t.detach().numpy().tobytes() for t in model.parameters()))


def build_load(path,spec,step=None):
    model=GeometryNet(spec)
    cost=json.loads((path/"cost.json").read_text())
    t=(path/f"step{step or cost['final_ckpt']}.pt")
    if step is None and receipt(t)!=cost["checkpoint_sha"]:
        raise ValueError("checkpoint digest changed")
    model.load_state_dict(torch.load(t,weights_only=True,map_location="cpu"))
    return model


def eval_endpoint(t):
    r,p=t
    z=endpoint((r,p))
    if z.get("fractional_rms") is None:
        f,h=np.asarray(p["F"]),np.asarray(p["H"])
        if np.isfinite(f).all() and np.isfinite(h).all() and np.linalg.det(h)>0:
            z["fractional_rms"]=rms(f,np.asarray(r["Y"]))
            z["cell_metric"]=spd_error(h,np.asarray(r["HY"]))
            z["continuous_recovered_despite_cif_fail"]=True
    z["uncertainty"]=p.get("uncertainty")
    return z


def metric_pairs(a,b,key,seed=12803):
    assert set(r["id"] for r in a)==set(r["id"] for r in b)
    lookup={r["id"]:r for r in b}
    by=defaultdict(list)
    for r in a:
        s=lookup[r["id"]]
        if r.get(key) is not None and s.get(key) is not None:
            by[s["e2_class"]].append((float(r[key]),float(s[key])))
    aa=np.array([np.sum(v,axis=0) for v in by.values()])
    n=np.array([len(v) for v in by.values()])
    drawn=np.random.default_rng(seed).integers(len(aa),size=(4000,len(aa)))
    boot=aa[drawn].sum(1)/n[drawn].sum(1)[:,None]
    x,y=aa.sum(0)/n.sum()
    low,high=np.quantile(boot[:,0]-boot[:,1],[.025,.975])
    sign= -1 if key in ("fractional_rms","cell_metric") else 1
    z=dict(delta=float(sign*(x-y)), ci=sorted([float(sign*low),float(sign*high)]), n=int(n.sum()), total=len(a))
    if key in ("fractional_rms","cell_metric") and y>0:
        z.update(relative=float((y-x)/y),relative_ci=np.quantile((boot[:,1]-boot[:,0])/boot[:,1].clip(1e-15),[.025,.975]).tolist())
    return z


def comparisons(a,b):
    return {k:metric_pairs(a,b,k) for k in ("fractional_rms","cell_metric","match","legality")}


def pass_quality(y):
    rms=y["fractional_rms"]
    guards=y["match"]["delta"]>=-.05 and y["legality"]["delta"]>=-.05 and y["cell_metric"]["relative"]>=-.05
    consistent=rms["n"]==rms["total"]
    rms_good=rms["relative"]>=.05 and rms["relative_ci"][0]>0
    structure=y["match"]["delta"]>=.05-1e-12 and y["match"]["ci"][0]>0 and rms["relative"]>=-.05
    return guards and consistent and (rms_good or structure)


def primary_gate(a,b,stage1):
    effects=comparisons(a,b)
    native=comparisons(a,stage1)
    first=pass_quality(effects)
    second=pass_quality(native)
    return dict(gate1=first,gate2=second,status="GO" if first and second else "CONDITIONAL GO" if first else "STOP",
                comparison=effects,native=native)


def compare_budget(a_path,a_spec,b_path,b_spec):
    left=[r for r in read_csv(a_path/"curve.csv") if r["stage"]=="supervised"]
    right=[r for r in read_csv(b_path/"curve.csv") if r["stage"]=="supervised"]
    ceiling=min(float(left[-1]["flops"]),float(right[-1]["flops"]))
    if int(left[-1]["step"])==0 or ceiling<=0:
        raise ValueError("missing measured FLOPs")
    def close(l,r):
        return abs(float(l["flops"])-float(r["flops"]))/max(float(l["flops"]),float(r["flops"]))
    lp,rp=min(((l,r) for l in left for r in right if max(float(l["flops"]),float(r["flops"]))<ceiling*1.12),
               key=lambda p: (close(*p)>.05, -min(float(p[0]["flops"]),float(p[1]["flops"])) if close(*p)<=.05 else close(*p)))
    a,b=(predict(build_load(path,spec,int(step["step"])),"discovery",CODES.get(spec.pretext),keep_path=False)
         for path,spec,step in ((a_path,a_spec,lp),(b_path,b_spec,rp)))
    return dict(steps=[int(lp["step"]),int(rp["step"])],samples=[int(lp["samples"]),int(rp["samples"])],
                flops=[int(lp["flops"]),int(rp["flops"])],fractional_cost_mismatch=close(lp,rp),
                discovery_rms=[score(a,"discovery")[0],score(b,"discovery")[0]],
                spent_wall_s=[float(lp["wall_s"]),float(rp["wall_s"])])


def evaluate_preds(preds):
    sources={r["id"]:r for r in RAW["discovery"]}
    with ProcessPoolExecutor(max_workers=12) as pool:
        data=list(pool.map(eval_endpoint,((sources[p["id"]],p) for p in preds),chunksize=8))
    arm=defaultdict(list)
    for a in data:
        arm[a["arm"]].append(a)
    return arm


def get_native():
    path=HOME/"shared/native.jsonl"
    if path.exists():
        old=journal(path)
        records=defaultdict(list)
        for r in old:
            records[r["arm"]].append(r)
        return records
    pred=[]
    for x in RAW["discovery"]:
        pred.extend([dict(id=x["id"],arm="Stage1",F=x["F0"],H=x["H0"],recorded_native_s=x["stage1_s"]),
                     dict(id=x["id"],arm="Stage2",F=x["F1"],H=x["H1"],recorded_native_s=x["stage12_s"])])
    r=evaluate_preds(pred)
    with path.open("x") as f:
        for rows in r.values():
            for x in rows:
                append(f,x)
    return r
