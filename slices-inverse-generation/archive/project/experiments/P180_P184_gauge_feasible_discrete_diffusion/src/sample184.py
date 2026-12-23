"""Validation-only schedule selection and frozen-prior fixed-composition generation."""
import argparse
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import random
from time import perf_counter
import numpy as np
import torch
from codec184 import ROOT, read_rows, edges, sha, write_csv, dump
from model184 import EventDenoiser, Spec
from gfs184 import DBM, bellman, smt_witness
from validate184 import native_packet

PHASE = ROOT / "P184_independent_generation"


def seed(tag, *items):
    return int(hashlib.sha256(json.dumps([tag,*items]).encode()).hexdigest()[:15],16)


def draw(logit, rng):
    return torch.multinomial(logit.softmax(-1).flatten(0,-2),1,generator=rng).reshape(logit.shape[:-1])


def propose(model,h,atoms,rng,wide):
    h=h[:,None,:].expand(-1,8,-1)
    p, pu = model.initial_heads(h,atoms)
    present = draw(p,rng)==1
    u=draw(pu,rng)
    v=draw(model.target_head(h,atoms,u),rng)
    limit=(atoms!=0).sum(1,keepdim=True) if wide else torch.ones((len(atoms),1),device=h.device,dtype=torch.long)
    fields=[]
    for axis in range(3):
        fields.append(draw(model.gain_head(h,u,v,axis,fields,limit),rng))
    pred=torch.stack([u,v,*[t-model.spec.bound for t in fields]],dim=-1)
    return torch.where(present.unsqueeze(-1),pred,-1)


@torch.inference_mode()
def generate(model,atom,group_id,steps,arm,reps=8):
    is_wide=arm!="B1"
    n=len(atom)
    dev=next(model.parameters()).device
    rr=np.random.default_rng(seed("paired reveal",group_id,steps,reps))
    rng=torch.Generator(device=dev).manual_seed(seed("paired proposal",group_id,steps,reps))
    a=torch.zeros((reps,model.spec.nodes),device=dev,dtype=torch.long)
    a[:,:n]=torch.tensor(atom,device=dev,dtype=torch.long)
    # Independent uniform reveal times give mask probability t/K at every level.
    # Conditional reveal probability for still masked slots from t to s is (t-s)/t.
    timeline=rr.integers(1,steps+1,size=(reps,model.spec.slots))
    raw=np.full((reps, model.spec.slots,5),-2,dtype=np.int64)
    graphs=[set() for _ in range(reps)]
    dbm=[DBM(n) for _ in range(reps)] if arm=="B6" else None
    res=[dict(arm=arm,request=f"{group_id}-{i}",status="PENDING",forwards=0,proposals=0,reject_dup=0,
              reject_gauge=0,checks=0,solve_s=0.0,step_count=steps,attempts=0,sampling_seed=seed("paired proposal",group_id,steps,reps))
         for i in range(reps)]
    started=perf_counter()
    num_forward=0
    for t in range(steps,0,-1):
        b,s=np.nonzero(timeline==t)
        if not len(b):
            continue
        x=torch.from_numpy(raw).to(dev)
        hidden=model(a,x,torch.full((reps,),t/steps,device=dev))
        num_forward+=1
        proposed=propose(model,hidden[b,s],a[b],rng,is_wide).cpu().numpy()
        for i,slot,trials in zip(b,s,proposed,strict=True):
            r=res[i]
            if r["status"]!="PENDING":
                continue
            r["forwards"]+=1
            for cand in trials:
                r["proposals"]+=1
                u,v,tx,ty,tz=map(int,cand)
                if u<0:
                    raw[i,slot]=cand
                    break
                e=(u,v,(tx,ty,tz))
                if e in graphs[i]:
                    r["reject_dup"]+=1
                    continue
                if arm in ("B5","B6"):
                    r["checks"]+=1
                    now=perf_counter()
                    ok = bellman(n,(*sorted(graphs[i]),e))[0] is not None if dbm is None else dbm[i].add(e)
                    r["solve_s"]+=perf_counter()-now
                    if not ok:
                        r["reject_gauge"]+=1
                        continue
                graphs[i].add(e)
                raw[i,slot]=cand
                break
            else:
                r["status"]="EVENT_PROPOSALS_EXHAUSTED"
    raw_sec=perf_counter()-started
    for i,r in enumerate(res):
        if r["status"]=="PENDING":
            assert (timeline[i]>=1).all() and (raw[i,:,0]>=-1).all()
            r["status"]="GRAPH"
        r["graph"]=tuple(sorted(graphs[i]))
        r["model_batch_s"]=raw_sec
        r["physical_batch_forwards"]=num_forward
        r["slot_events"]=raw[i].tolist()
    return res


def readout(items,atoms):
    from gain179 import c2, C2, as_words
    from codec184 import switch
    for r in items:
        arm=r["arm"]
        r.update(gauge=False,serialized=False,C2=False,native=False,slices="",readout_s=0.,terminal_solve_s=0.)
        if r["status"]!="GRAPH":
            continue
        started=perf_counter()
        g=r["graph"]
        if arm in ("B1","B2"):
            w=tuple([(0,0,0)]*len(atoms)) if all(max(map(abs,q))<=1 for _,_,q in g) else None
        elif arm=="B3":
            w=smt_witness(len(atoms),g)
        else:
            w=bellman(len(atoms),g)[0]
        r["terminal_solve_s"]=perf_counter()-started
        r["gauge"]=w is not None
        if w is None:
            r["status"]="NO_NATIVE_RANGE_REPRESENTATIVE" if arm in ("B1","B2") else "GAUGE_INFEASIBLE"
        elif not g:
            r["status"]="EMPTY_GRAPH"
        else:
            if arm in ("B1","B2"):
                text=" ".join(as_words((),atoms,g))
                s=[dict(native=C2.native(text),c2=c2(text.split()),representative=text,attempt=0)]
                raw=text if s[0]["native"] and s[0]["c2"] else None
            else:
                raw,s=native_packet(len(atoms),g,w,atoms,(),r["request"])
            r.update(serialized=True,C2=any(x["c2"] for x in s),native=any(x["native"] for x in s),attempts=len(s),
                     readout_trials=s,slices=raw or "",status="ACCEPTED" if raw else "NATIVE_OR_C2_REJECTED")
            if arm not in ("B1","B2"):
                r["projected_graph"]=switch(g,w)
        r["readout_s"]=perf_counter()-started
        r["atom_labels"]=atoms
    return items


def get_model(arm, step, device):
    ckpt = ROOT / "P183_gpu_training" / f"{arm}_18001_gpu_step{step}.pt"
    with torch.serialization.safe_globals([torch.torch_version.TorchVersion]):
        state=torch.load(ckpt,map_location="cpu",weights_only=True)
    model=EventDenoiser(Spec(**state["spec"])).to(device)
    model.load_state_dict(state["values"],strict=True)
    return model.eval(),sha(ckpt)


def select(rows, split, n, scope):
    sorted_ix=sorted((i for i,r in enumerate(rows) if r["split"]==split),key=lambda i:seed("targets",scope,rows[i]["id"]))
    seen=set()
    selected=[]
    for i in sorted_ix:
        q=rows[i]["composition"]
        if q in seen:
            continue
        seen.add(q)
        selected.append(i)
        if len(selected)==n:
            break
    assert len(selected)==n
    return selected


def main(args):
    started=perf_counter()
    assert os.environ.get("P184_GPU_UUID","").startswith("GPU-")
    assert torch.cuda.device_count()==1
    torch.set_float32_matmul_precision("high")
    rows=list(read_rows())
    contract=json.loads((ROOT/"data/domain.json").read_text())
    atoms={a:i+1 for i,a in enumerate(contract["elements"])}
    if args.phase=="validation":
        panel=select(rows,"Validation",16,"validation")
        budget=(8,16,32,64)
        repeats=4
        policies=("B1","B2")
        history=[]
        for arm in policies:
            for step in (2000,4000,6000):
                model,digest=get_model(arm,step,"cuda")
                for schedule in budget:
                    # For B2 schedule selection, include the readout that maps to its supported raw domain.
                    data=[]
                    for i in panel:
                        r=rows[i]
                        rollout=generate(model,[atoms[a] for a in r["atoms"]],r["id"],schedule,arm,repeats)
                        for v in rollout:
                            v["checkpoint"]=digest
                        if arm=="B2":
                            for v in rollout:
                                v["arm"]="B4"
                        data.extend(readout(rollout,r["atoms"]))
                    history.append(dict(arm=arm,schedule=schedule,step=step,N=len(data),
                        graph_pass=sum(r["status"]=="ACCEPTED" for r in data),checkpoint=digest,
                        summed_batch_plus_readout_s=sum(r["model_batch_s"]/repeats+r["readout_s"] for r in data)))
                    print(history[-1],flush=True)
        write_csv(PHASE/"P184_Validation_Schedule_Selection.csv",history)
        chosen={arm:max((h for h in history if h["arm"]==arm),key=lambda x:(x["graph_pass"],-x["summed_batch_plus_readout_s"]))
                for arm in policies}
        dump(ROOT/"data"/"schedule_lock.json",chosen)
    else:
        lock=json.loads((ROOT/"data"/"schedule_lock.json").read_text())
        panel=select(rows,"Calibration",64,"discovery")
        write_csv(PHASE/"P184_Discovery_Targets.csv", [dict(id=rows[i]["id"],composition=rows[i]["composition"],elements=" ".join(rows[i]["atoms"])) for i in panel])
        for target_arm in args.arms.split(","):
            conf=lock["B1" if target_arm=="B1" else "B2"]
            model,digest=get_model(conf["arm"],conf["step"],"cuda")
            assert digest==conf["checkpoint"]
            t=perf_counter()
            destination=PHASE/f"{target_arm}_raw.jsonl"
            with destination.open("x") as out:
                for i in panel:
                    raw=rows[i]
                    s=conf["schedule"]
                    parent="B2" if target_arm in ("B3","B4") else target_arm
                    candidate=generate(model,[atoms[a] for a in raw["atoms"]],raw["id"],s,parent)
                    for r in candidate:
                        r.update(arm=target_arm, composition=raw["composition"],target_id=raw["id"],checkpoint=digest)
                    candidate=readout(candidate,raw["atoms"])
                    for r in candidate:
                        out.write(json.dumps(r)+"\n")
                    out.flush()
            print(target_arm,"wall_s",perf_counter()-t,flush=True)
    dump(PHASE/f"{args.phase}_resource.json",dict(phase=args.phase,seconds=perf_counter()-started,
          peak_memory=torch.cuda.max_memory_allocated(),uuid=os.environ["P184_GPU_UUID"]))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("phase",choices=["validation","discovery"])
    p.add_argument("--arms",default="B1,B2,B3,B4,B5,B6")
    main(p.parse_args())
