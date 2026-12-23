"""Matched single-GPU pilot training, with locked inputs, model states and budgets."""
from collections import defaultdict
from pathlib import Path
import argparse
import json
import os
import random
import shutil
import socket
import subprocess
from time import monotonic, time

import numpy as np
import torch

from p141core import DATA, MAN, ROOT, SUB, V4, csv_rows, gzip_rows, identity, read, save, sha, table
from model141 import EventModel, batch, nll, native_dual, event_forward, rank_forward, preference_logprob, preference_loss
from condition141 import part

SCHEDULE=MAN/"pilot_training_design.json"
ARM_TO_NUMBER={"T01":142,"T02":143,"T03":144}


def proc(cmd):
    return subprocess.check_output(cmd,text=True,timeout=8).strip()


class GpuGuard:
    def __init__(self, lease, allow_own=False):
        self.lk=read(lease)
        self.uuid=self.lk["uuid"]
        assert socket.gethostname().split(".")[0]==self.lk["host"]
        assert os.environ["CUDA_VISIBLE_DEVICES"]==self.uuid
        self.max_s=self.lk["wall_s"]
        self.start=float(self.lk["start_epoch"])
        self.phase=self.lk["declaration"]
        self.last=0.
        self.log=Path(lease).with_suffix(".guard.jsonl")
        self.check(force=True,allow_own=allow_own)

    def check(self,force=False,allow_own=True):
        now=time()
        if now-self.start>=self.max_s or (ROOT/"STOP_GPU").exists():
            raise TimeoutError("GPU phase lease expired or manually stopped")
        if force or now-self.last>=15:
            cmd=["nvidia-smi","-i",self.uuid]
            fields="gpu_uuid,pid,used_memory"
            procs=[x.split(", ") for x in proc(cmd+[f"--query-compute-apps={fields}","--format=csv,noheader,nounits"]).splitlines()]
            allowed={int(x) for x in self.lk["idle_resident_pids"]}
            if allow_own:allowed.add(os.getpid())
            # PID taken from the host Python process, i.e., same namespace as NVIDIA.
            ids={int(v[1]) for v in procs}
            assert ids<=allowed,(ids,allowed)
            assert all(int(a[2])<=512 for a in procs if int(a[1])!=os.getpid())
            # Check resident jobs have not entered actual compute rather than
            # infer concurrency solely from the memory totals.
            pmon=proc(["nvidia-smi","pmon","-i",str(self.lk["index"]),"-s","u","-c","1"])
            for raw in pmon.splitlines():
                v=raw.split()
                if len(v)>4 and v[0].isdigit() and v[1].isdigit() and int(v[1])!=os.getpid():
                    if int(v[1]) not in allowed or v[3] not in {"-","0"} or v[4] not in {"-","0"}:
                        raise RuntimeError("External GPU job has become active: "+raw)
            with self.log.open("a") as f:
                f.write(json.dumps(dict(epoch=now,stage=self.phase,pids=list(ids),pmon=pmon))+"\n")
            self.last=now


def make_items(direction):
    a=list(gzip_rows(DATA/"dataset_A_snapshot.jsonl.gz"))
    by={r["id"]:r for r in a}
    if direction=="T01":
        rows=[by[r["id"]]|r for r in gzip_rows(DATA/"T01_queries.jsonl.gz")]
    elif direction=="T02":
        event={r["id"]:r for r in gzip_rows(DATA/"dataset_B_events.jsonl.gz")}
        rows=[r for r in a if r["id"] in event and r["seq_sha"]==event[r["id"]]["seq_sha"]]
    elif direction=="T03":
        rows=[r|{"split":r["fold"]} for r in gzip_rows(DATA/"dataset_C_preferences_v2.jsonl.gz")]
    else:raise ValueError(direction)
    validation=sorted((r for r in a if r["split"]=="Validation"),key=lambda x:identity("P141|validation_nll|"+x["id"]))[:32]
    assert len(validation)==32
    return [r for r in rows if r["split"]=="Train"],validation


def tape(length,steps,batch,seed):
    gen=np.random.Generator(np.random.PCG64DXSM(seed))
    ids=[]
    while len(ids)<steps*batch:
        ids.extend(gen.permutation(length).tolist())
    return np.array(ids[:steps*batch],dtype=np.int64).reshape(steps,batch)


def stratified(items, arm):
    # Second fairness experiment. Restrict to the same within-pool sample
    # counts, but contrast representative vs strong margin preference selection.
    if not arm.endswith("_pool"):return items
    groups=defaultdict(list)
    for x in items:groups[x["comp"]].append(x)
    result=[]
    for k,q in sorted(groups.items()):
        selection=(lambda row:-(row["rejected_error"]-row["chosen_error"])) if arm=="T03_Weighted_pool" else (
                     lambda row:identity("P144 representative|"+row["chosen"]+"|"+row["rejected"]))
        result.extend(sorted(q,key=selection)[:2])
    return result


@torch.inference_mode()
def base_val(model, rows):
    model.eval()
    val=0.; num=0
    for i in range(0,len(rows),4):
        x,y,c,s,*_=batch(rows[i:i+4],"cuda")
        l,n=nll(model(x,prop=c,sym=s)[0],y)
        val+=float(l.sum())
        num+=int(n.sum())
    return val/num


def train_one(ck,arm,guard):
    cfg=read(SCHEDULE)
    direction=arm.split("_")[0]
    t0=monotonic()
    assert arm in cfg[direction]["arms"] and read(MAN/"engineering_gate.json")["status"]=="PASS"
    if direction=="T03":assert read(DATA/"C_receipt_v2.json")["preference_scientific_pass"]
    train,use=make_items(direction)
    train=stratified(train,arm)
    assert train
    suffix=arm.removesuffix("_pool")
    directory=SUB[ARM_TO_NUMBER[direction]]/"training"/arm
    directory.mkdir(parents=True)
    tp=tape(len(train),max(cfg[direction]["checkpoints"]),cfg["micro_batch"],cfg["training_seed"])
    np.save(directory/"sample_tape.npy",tp,allow_pickle=False)
    s0=cfg["training_seed"]
    torch.manual_seed(s0)
    torch.cuda.manual_seed(s0)
    torch.set_num_threads(1)
    random.seed(s0)
    m=native_dual(ck,"cuda")
    core=EventModel(m,arm).cuda() if direction=="T02" else m
    opt=torch.optim.AdamW(core.parameters(),lr=cfg["learning_rate"],betas=(.9,.95),weight_decay=.01)
    reference={}
    if direction=="T03":
        # Read-only reference probabilities cached before any optimization.
        m.eval()
        with torch.inference_mode():
            for i in range(0,len(train),8):
                guard.check()
                values,_=preference_logprob(m,train[i:i+8],"cuda")
                easy,hard=values.detach().cpu().chunk(2)
                for j,(a,b) in enumerate(zip(easy,hard)):reference[i+j]=(float(a),float(b))
        save(directory/"reference_logp.json",reference)
    initial=base_val(m,use)
    start=torch.cuda.Event(enable_timing=True)
    end=torch.cuda.Event(enable_timing=True)
    torch.cuda.reset_peak_memory_stats()
    processed=0
    best=None
    records=[]
    with (directory/"updates.jsonl").open("x",buffering=1) as log:
        for i,index in enumerate(tp,1):
            guard.check()
            sampled=[train[j] for j in index]
            for pg in opt.param_groups:pg["lr"]=cfg["learning_rate"]*min(1.,i/cfg["warmup_updates"])
            core.train()
            opt.zero_grad(set_to_none=True)
            now=monotonic()
            start.record()
            with torch.autocast("cuda",dtype=torch.bfloat16):
                if direction=="T01":loss,stat=rank_forward(core,sampled,"cuda",arm)
                elif direction=="T02":loss,stat=event_forward(core,sampled,"cuda")
                else:
                    prob,length=preference_logprob(core,sampled,"cuda")
                    a,b=zip(*(reference[int(k)] for k in index))
                    ref=torch.tensor(a+b,dtype=prob.dtype,device=prob.device)
                    loss,acc=preference_loss(prob,length,ref,sampled,suffix)
                    stat=dict(tokens=int(length.sum()),aux_accuracy=acc,main_nll=float((-prob/length).mean().detach()))
            assert bool(torch.isfinite(loss))
            loss.backward()
            norm=torch.nn.utils.clip_grad_norm_(core.parameters(),cfg["gradient_clip"],error_if_nonfinite=True)
            opt.step()
            end.record()
            end.synchronize()
            processed+=stat["tokens"]
            line=dict(step=i,loss=float(loss.detach()),lr=opt.param_groups[0]["lr"],gradient_norm=float(norm),
                      tokens_total=processed,gpu_event_s=start.elapsed_time(end)/1000,step_wall_s=monotonic()-now,**stat)
            log.write(json.dumps(line,allow_nan=False)+"\n")
            if i in cfg[direction]["checkpoints"]:
                val=base_val(m,use)
                path=directory/f"step_{i:04d}.pt"
                tmp=path.with_suffix(".partial")
                torch.save(dict(model=m.state_dict(),aux={} if core is m else
                    {k:v for k,v in core.state_dict().items() if not k.startswith("base.")},
                    step=i,init_sha256=ck["sha256"],arm=arm,seed=s0,
                    rng_cpu=torch.get_rng_state(),rng_cuda=torch.cuda.get_rng_state()),tmp)
                tmp.replace(path)
                new=line|dict(validation_nll=val,validation_initial_nll=initial,checkpoint=str(path),
                              checkpoint_sha256=sha(path),peak_memory=torch.cuda.max_memory_allocated(),
                              train_size=len(train),effective_epochs=i*cfg["micro_batch"]/len(train))
                records.append(new)
                if best is None or val<best["validation_nll"]:best=new
                print(arm,i,"NLL",val,"GPU secs since arm start",monotonic()-t0,flush=True)
    assert best is not None
    table(directory/"checkpoints.csv",records)
    save(directory/"training_receipt.json",dict(arm=arm,validation_selected=best,initial_sha=ck["sha256"],
         backbone_parameters=sum(p.numel() for p in m.parameters()),trainable_parameters=sum(p.numel() for p in core.parameters()),
         gpu_clock_s=monotonic()-t0,train_items=len(train),unique_training_groups=len({r.get("composition",r.get("comp")) for r in train}),
         updates=len(tp),total_tokens=processed,base_CIF_property_protocol="frozen P116 baselines"))
    return ck|{"path":best["checkpoint"],"sha256":best["checkpoint_sha256"]}


def run(lease):
    guard=GpuGuard(lease,allow_own=False)
    assert str(torch.cuda.get_device_properties(0).uuid) in (guard.uuid,guard.uuid.removeprefix("GPU-"))
    assert torch.cuda.device_count()==1
    cfg=read(SCHEDULE)
    tests=read(MAN/"engineering_gate.json")
    assert tests["status"]=="PASS"
    for file in read(MAN/"gpu_input_lock.json")["inputs"]:
        assert sha(file["path"])==file["sha256"]
    ck=read(MAN/"baseline_checkpoints.json")["dual"][0]
    targets=read(MAN/"discovery_targets.json")[:12]
    stage=DATA/"gpu_discovery"
    stage.mkdir()
    actual={}
    for name in ("DUAL_CENTER","CURRENT_C2"):
        guard.check()
        part(name,ck,targets,stage,"cuda",guard=guard)
    for direction in ("T01","T02","T03"):
        begun=monotonic()
        for arm in cfg[direction]["arms"]:
            guard.check()
            if monotonic()-begun>cfg[direction]["phase_gpu_h_max"]*3600:
                raise TimeoutError(direction+" GPU cap")
            w=train_one(ck,arm,guard)
            # Reselected checkpoint is inferred by bare main model for all arms.
            part(arm,w,targets,stage,"cuda",guard=guard)
        actual[direction]=monotonic()-begun
    save(MAN/"gpu_inner_receipt.json",dict(status="PASS",arms=actual,device=guard.uuid,
            host=socket.gethostname(),seconds_since_lease=time()-guard.start,training_seed=cfg["training_seed"]))
    print("all GPU pilot arms complete",actual,flush=True)


if __name__=="__main__":
    import sys
    run(Path(sys.argv[1]))
