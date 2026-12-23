"""Frozen readout for the channel arms and historical/continued B1 baselines."""
import argparse
import csv
import json
import os
from pathlib import Path
from time import perf_counter
import numpy as np
import torch

from data189 import ROOT,D,OLD,GAINS,PAIRS,seed,read_rows,write_csv,dump,sha
from pmd189 import PairDenoiser,group_ids,ARMS,AT_INFERENCE,choose
from model184 import EventDenoiser,Spec
from sample184 import generate as historical_generate, get_model as historical_load

P=ROOT/"P189_independent_validation"
EARLY=("B1_historical","M0","C1","C2_random","C3_periodic")


@torch.inference_mode()
def dense_generate(model,a,request_id,steps,arm,draws):
    dn,mode=AT_INFERENCE[arm]
    noise=ARMS[dn].noise
    ng=len(a)
    dev=next(model.parameters()).device
    ids=group_ids(noise,ng,dev)
    Pn=len(ids); nvars=int(ids.max())+1
    random=torch.Generator(device=dev).manual_seed(seed("paired explicit channels",request_id,steps,draws))
    all_u=torch.randint(1,steps+1,(draws,Pn*27),device=dev,generator=random)
    time_map=all_u[:,ids]
    atom=torch.zeros((draws,20),dtype=torch.long,device=dev)
    atom[:,:ng]=torch.as_tensor(a,device=dev)
    noisy=torch.zeros((draws,210,27),device=dev,dtype=torch.long)
    noisy[:,:Pn]=2
    htime=0.; stime=0.; active=0
    began=perf_counter()
    for t in range(steps,0,-1):
        # Identical random draw budget for each slot and step, independent of outcomes.
        # Disclosing a subset of the group means marginalizing full completion by sampling it first.
        tape=torch.rand((draws,210,27),device=dev,generator=random)
        ct=torch.rand((draws,210),device=dev,generator=random)
        todo=time_map==t
        if not bool(todo.any()):
            continue
        unknown=noisy==2
        assert not bool((todo & ~unknown[:,:Pn]).any())
        now=perf_counter()
        logit,k=model(atom,noisy,torch.full((draws,),t/steps,device=dev))
        torch.cuda.synchronize()
        htime+=perf_counter()-now
        now=perf_counter()
        proposed=choose(logit,k,unknown,mode,tape,ct)
        noisy[:,:Pn]=torch.where(todo,proposed[:,:Pn],noisy[:,:Pn])
        torch.cuda.synchronize()
        stime+=perf_counter()-now
        active+=1
    assert not bool((noisy==2).any())
    out=noisy.cpu().numpy()
    elapsed=perf_counter()-began
    info=[]
    for j,v in enumerate(out):
        where=np.argwhere(v[:Pn])
        graph=tuple(sorted((*PAIRS[int(i)],GAINS[int(c)]) for i,c in where))
        info.append(dict(request=f"{request_id}-{j}",graph=graph,status="GRAPH",forwards=active,
             proposals=0,reject_dup=0,reject_gauge=0,checks=0,solve_s=0,step_count=steps,
             physical_batch_forwards=active,model_batch_s=elapsed,model_only_batch_s=htime,
             set_sample_batch_s=stime,noise=noise,sample_policy=mode,
             sampling_seed=seed("paired explicit channels",request_id,steps,draws)))
    return info


def readout(out,atoms):
    from gain179 import C2,as_words,c2
    for r in out:
        r.update(serialized=False,native=False,C2=False,slices="",native_s=0.0,c2_s=0.0,readout_s=0.0,
                 atom_labels=atoms)
        if r["status"]!="GRAPH":
            continue
        graph=r["graph"]
        if not graph:
            r["status"]="EMPTY_GRAPH"
            continue
        start=perf_counter()
        words=as_words((),atoms,graph)
        r["serialized"]=True
        text=" ".join(words)
        t=perf_counter()
        r["C2"]=c2(words)
        r["c2_s"]=perf_counter()-t
        t=perf_counter()
        r["native"]=C2.native(text)
        r["native_s"]=perf_counter()-t
        r["readout_s"]=perf_counter()-start
        r["slices"]=text if r["C2"] and r["native"] else ""
        r["status"]="ACCEPTED" if r["slices"] else "NATIVE_OR_C2_REJECTED"
    return out


def model_for(arm,step,dev="cuda"):
    if arm=="B1_historical":
        return historical_load("B1",2000,dev)
    trained=AT_INFERENCE.get(arm,(arm,None))[0]
    path=ROOT/"data"/"training"/f"{trained}_18501"/f"step{step}.pt"
    obj=torch.load(path,map_location="cpu",weights_only=True)
    spec=Spec(**obj["config"]["arch"])
    model=(EventDenoiser(spec) if arm=="M0" else PairDenoiser(spec)).to(dev)
    model.load_state_dict(obj["values"],strict=True)
    return model.eval(),sha(path)


def rollout(arm,panel,rows,symbols,steps,train_step,draws):
    model,digest=model_for(arm,train_step)
    for target in panel:
        r=rows[target]
        a=[symbols[i] for i in r["atoms"]]
        cohort=r["id"]
        if arm in ("M0","B1_historical"):
            candidate=historical_generate(model,a,cohort,steps,"B1",draws)
        else:
            candidate=dense_generate(model,a,cohort,steps,arm,draws)
        for v in candidate:
            v.update(arm=arm,checkpoint=digest,composition=r["composition"],target_id=r["id"])
        yield readout(candidate,r["atoms"])


def main(args):
    assert os.environ["P189_GPU_UUID"]==os.environ["CUDA_VISIBLE_DEVICES"]
    assert torch.cuda.device_count()==1
    torch.set_float32_matmul_precision("high")
    symbol={a:i+1 for i,a in enumerate(json.loads((D/"domain.json").read_text())["elements"])}
    rows=list(read_rows())
    panel=json.loads((D/"panels.json").read_text())
    started=perf_counter()
    arms=args.arms.split(",")
    if args.phase=="validation":
        data=[]
        control=panel["Validation"]
        for arm in arms:
            grid=[(24000,k) for k in (8,16,32,64)] if arm!="B1_historical" else [(2000,8)]
            if arm!="B1_historical":
                grid.extend([(6000,8),(12000,8)])
            for ep,t in grid:
                res=[q for batch in rollout(arm,control,rows,symbol,t,ep,4) for q in batch]
                n=len(res)
                elapsed=sum(q["model_batch_s"]/4+q["readout_s"] for q in res)
                data.append(dict(arm=arm,train_step=ep,steps=t,count=n,
                    accepted=sum(q["status"]=="ACCEPTED" for q in res),c2=sum(q["C2"] for q in res),
                    native=sum(q["native"] for q in res),model_s=sum(q["model_batch_s"]/4 for q in res),graph_run_s=elapsed,
                    checkpoint_sha=res[0]["checkpoint"]))
                print(data[-1],flush=True)
        write_csv(P/"P189_Validation_Schedule_Grid.csv",data)
        lock={}
        for arm in arms:
            items=[x for x in data if x["arm"]==arm and (arm=="B1_historical" or x["train_step"]==24000)]
            high=max(x["accepted"] for x in items)
            # With 96 requests a count of one is the smallest relaxable difference.
            lock[arm]=min((x for x in items if x["accepted"]>=high-1),
                          key=lambda z:(z["steps"],z["graph_run_s"]))
        dump(D/"schedule_lock.json",lock)
    else:
        config=json.loads((D/"schedule_lock.json").read_text())
        for arm in arms:
            s=config[arm]
            done=P/f"{arm}_raw.jsonl"
            n=0; now=perf_counter()
            with done.open("x") as f:
                for res in rollout(arm,panel["Discovery"],rows,symbol,s["steps"],s["train_step"],8):
                    assert res[0]["checkpoint"]==s["checkpoint_sha"]
                    for r in res:
                        f.write(json.dumps(r,ensure_ascii=False)+"\n")
                    f.flush()
                    n+=len(res)
            assert n==512
            print("DISCOVERY",arm,n,perf_counter()-now,flush=True)
    dump(P/(args.phase+"_receipt.json"),dict(phase=args.phase,wall_s=perf_counter()-started,arms=arms,
                                      peak_allocated_cuda_bytes=torch.cuda.max_memory_allocated(),uuid=os.environ["P189_GPU_UUID"]))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("phase",choices=["validation","discovery"])
    p.add_argument("--arms",default=",".join(EARLY))
    main(p.parse_args())
