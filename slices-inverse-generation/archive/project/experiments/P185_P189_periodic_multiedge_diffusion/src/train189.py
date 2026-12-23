"""Continuation from the same immutable B1 checkpoint, with paired training exposure."""
import argparse
from collections import defaultdict
from dataclasses import asdict
import csv
import json
import os
from pathlib import Path
import time
import numpy as np
import torch
from torch.nn.functional import pad
from data189 import ROOT,D,OLD,sha,dump
from pmd189 import PairDenoiser,ARMS,group_ids,corrupt,loss_eval
from model184 import EventDenoiser,Spec,objective


def ancestral():
    path=OLD/"P183_gpu_training/B1_18001_gpu_step6000.pt"
    pinned=next(line.split()[0] for line in (OLD/"SHA256SUMS").read_text().splitlines() if line.split()[-1]=="P183_gpu_training/B1_18001_gpu_step6000.pt")
    assert sha(path)==pinned
    with torch.serialization.safe_globals([torch.torch_version.TorchVersion]):
        ckpt=torch.load(path,map_location="cpu",weights_only=True)
    return ckpt,pinned


def config(net,arm,args,source):
    return dict(arm=arm,seed=args.seed,steps=args.steps,batch=args.batch,source_sha256=source,device=str(args.device),
      arch=asdict(net.spec),params=sum(z.numel() for z in net.parameters()),lr=3.5e-4,optim="AdamW reset",
      TF32=True,timeout=args.limit,uuid=os.environ.get("P189_GPU_UUID",""),src_sha=sha(Path(__file__)),
      model_sha=sha(Path(__file__).with_name("pmd189.py")))


def load_data(device):
    fmt=json.loads((D/"domain.json").read_text())
    assert sha(D/"channels.npz")==fmt["channel_sha"]
    arr=np.load(D/"channels.npz")
    nodes=torch.as_tensor(arr["atoms"],device=device,dtype=torch.long)
    channel=torch.as_tensor(np.unpackbits(arr["graph"],axis=-1,count=27),device=device,dtype=torch.bool)
    historical=torch.as_tensor(np.load(OLD/"data/graphs.npz")["raw"],device=device,dtype=torch.long)
    train=np.array(fmt["indices"]["Train"])
    v=np.random.default_rng(185189).choice(fmt["indices"]["Validation"],256,replace=False)
    return nodes,channel,historical,train,v


def main(args):
    start=time.monotonic()
    dev=torch.device(args.device)
    gpu=dev.type=="cuda"
    if gpu:
        assert os.environ["P189_GPU_UUID"]==os.environ["CUDA_VISIBLE_DEVICES"]
        assert torch.cuda.device_count()==1
        torch.set_float32_matmul_precision("high")
    torch.set_num_threads(2)
    h=ROOT/"data"/"training"/f"{args.arm}_{args.seed}"
    h.mkdir(parents=True,exist_ok=False)
    src,pinned=ancestral()
    nodes,dense,raw,tr,val=load_data(dev)
    spec=Spec(**src["spec"])
    mode=ARMS.get(args.arm)
    if mode:
        table=torch.full((21,210,27),-1,dtype=torch.long,device=dev)
        tables={}
        for m in (mode.noise,"iid","periodic"):
            arr=torch.full_like(table,-1)
            for n in range(1,21):
                ids=group_ids(m,n,dev)
                arr[n,:len(ids)]=ids
            tables[m]=arr
    def sample(net,ix,rng,kind=None):
        aa=nodes[ix]
        t=torch.rand(len(aa),generator=rng,device=dev)*.96+.04
        if mode is None:
            x=raw[ix]
            tape=torch.rand(x.shape[:2],generator=rng,device=dev)
            es=objective(net,aa,x,t,tape,False)
            return es[0],dict(tp=es[1],positive=es[2],hits=es[3],total=es[4])
        clean=dense[ix]
        tape=torch.rand((len(aa),210*27),generator=rng,device=dev)
        state,hidden,_=corrupt(clean,tables[kind or mode.noise][aa.ne(0).sum(-1)],tape,t)
        lo,k=net(aa,state,t)
        return loss_eval(lo,k,clean,hidden,mode.loss)
    def evaluation(net,ids,kind=None):
        net.eval()
        stat=defaultdict(float)
        gen=torch.Generator(device=dev).manual_seed(185902)
        with torch.inference_mode():
            for ix in np.array_split(ids,max(1,len(ids)//16)):
                i=torch.as_tensor(ix,device=dev)
                loss,s=sample(net,i,gen,kind)
                stat['loss']+=loss.item()*len(ix)
                for k,v in s.items():
                    stat[k]+=v.item()
        net.train()
        stat["eval_loss"]=stat.pop("loss")/len(ids)
        stat["event_or_positive_recall"]=stat["tp"]/max(1,stat["positive"])
        if mode:
            stat["precision"]=stat["tp"]/max(1,stat["pred"])
            stat["f1"]=2*stat["tp"]/max(1,stat["positive"]+stat["pred"])
            stat["group_exact"]=stat["grouped"]/max(1,stat["groups"])
            stat["multiple_exact"]=stat["multi"]/max(1,stat["multigroups"])
            stat["count_mae"]=stat["count_abs"]/max(1,stat["groups_all"])
        return dict(stat)
    queue=(("overfit32",tr[:32],tr[:32],180),("overfit128",tr[:128],tr[:128],280),("train",tr,val,args.steps))
    if not gpu:
        queue=(("mock",tr[:2],tr[:2],2),)
    receipt=(h/"updates.jsonl").open("x")
    for stage,train_ix,ev,steps in queue:
        torch.manual_seed(args.seed)
        random=np.random.default_rng(args.seed)
        gen=torch.Generator(device=dev).manual_seed(args.seed)
        if mode is None:
            model=EventDenoiser(spec)
            model.load_state_dict(src["values"],strict=True)
        else:
            model=PairDenoiser(spec)
            model.transfer(src["values"])
        model=model.to(dev)
        cfg=config(model,args.arm,args,pinned)
        dump(h/"config.json",cfg)
        opt=torch.optim.AdamW(model.parameters(),lr=cfg["lr"],fused=gpu)
        baseline=evaluation(model,ev)
        for step in range(1,steps+1):
            if time.monotonic()-start>=args.limit-40:
                raise TimeoutError("arm nearing bounded GPU allowance")
            ix=torch.as_tensor(random.choice(train_ix,args.batch),device=dev)
            loss,_=sample(model,ix,gen)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            norm=torch.nn.utils.clip_grad_norm_(model.parameters(),1.0)
            opt.step()
            if step in (1,1000,3000,6000,12000,24000,steps):
                assert torch.isfinite(loss) and torch.isfinite(norm)
                own=evaluation(model,ev)
                cross={k:evaluation(model,ev,k) for k in ("iid","periodic")} if mode and stage=="train" else {}
                ckpt=None
                if stage=="train" and step in (1000,3000,6000,12000,24000,steps):
                    ckpt=h/f"step{step}.pt"
                    torch.save(dict(values=model.state_dict(),config=cfg),ckpt)
                row=dict(arm=args.arm,stage=stage,step=step,optim_loss=loss.item(),gradient_norm=norm.item(),
                    metrics=own,baseline=baseline,common_corruption=cross, gpu_allocated=torch.cuda.max_memory_allocated() if gpu else 0,
                    wall_s=time.monotonic()-start,seen_in_phase=step*args.batch,checkpoint=str(ckpt) if ckpt else None)
                receipt.write(json.dumps(row)+"\n")
                receipt.flush()
                print(stage,step,own["eval_loss"],own["event_or_positive_recall"],row["wall_s"],flush=True)
        if gpu and stage.startswith("overfit") and mode:
            if not (own["eval_loss"]<baseline["eval_loss"] and own["f1"]>baseline["f1"]):
                raise RuntimeError("small sample learning gate failed before full train")
    receipt.close()
    dump(h/"receipt.json",dict(status="PASS",data_sha=sha(D/"channels.npz"),wall_s=time.monotonic()-start,**cfg))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("arm",choices=["M0",*ARMS])
    p.add_argument("--device",default="cuda")
    p.add_argument("--seed",type=int,default=18501)
    p.add_argument("--batch",type=int,default=32)
    p.add_argument("--steps",type=int,default=24000)
    p.add_argument("--limit",type=int,default=3540)
    main(p.parse_args())
