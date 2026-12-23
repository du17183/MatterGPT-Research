"""Real frozen condition response and B2/C2 generation with the native dual property stem."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
from time import perf_counter
from types import MethodType, FunctionType
import hashlib
import math
import sys

import numpy as np
import torch

from p141core import DATA, ROOT, MAN, SUB, P, SYSTEMS, WINDOW, identity, dual_identity, csv_rows, table, save, read, sha, p116_identity, vocab
from model141 import native_dual, event_ids, sequence, EOS, BOS, grammar_objects, nll
from b2_prompt import ScopedScheduler
from inference.scheduler_interface import Scheduler, SchedulerConfig
from request_state_manager import stream

CPU = DATA/"baseline_response"
PAIR_ARM=("LL","LH","HL","HH")
DIAGNOSTIC_ARMS=(*PAIR_ARM,"DUAL_CENTER","CURRENT_C2")


def inputs(specs, grammar, device):
    p=torch.tensor([[r["condition"]["formation_energy_per_atom"],r["model_gap_input"]] for r in specs],
                    device=device,dtype=torch.float32)
    if not torch.isfinite(p).all():raise ValueError("Missing/nonfinite model property input")
    return p,torch.eye(7,device=device)[[SYSTEMS.index(r["target_system"]) for r in specs]]


class DualScheduler(ScopedScheduler):
    def __init__(self, model, grammar, cfg, device, trace=False):
        super().__init__(model,grammar,cfg,device,trace=trace)
        step=Scheduler._step
        env=dict(step.__globals__,tensor_inputs=inputs)
        self._step=MethodType(FunctionType(step.__code__,env,step.__name__),self)


def setup(device, tag, checkpoint):
    lk=p116_identity()
    if tag=="CURRENT_C2":
        from generate115 import setup as old
        x=next(x for x in lk["models"] if x["training_seed"]==9301)
        return (*old(lk,x,device),x["sha256"])
    g,_,_=grammar_objects()
    m=native_dual(checkpoint,device).eval()
    service=lk["config"]["service"]
    c=SchedulerConfig(**(service|{"checkpoint_sha256":checkpoint["sha256"]}))
    return m,g,c,checkpoint["sha256"]


def parameter(t,mode):
    e=float(t["target"]);g=float(t["reference_gap"])
    if mode in PAIR_ARM:
        e=max(-2.25,e-.35) if mode[0]=="L" else min(-.30,e+.35)
        g=max(0,g-.5) if mode[1]=="L" else min(3.5,g+.5)
    return e,g


def specs(targets,seed,mode,treatment=""):
    for j,t in enumerate(targets):
        e,g=parameter(t,treatment or mode)
        for k in range(8):
            key=f"P141-20261202-{seed}-{t['target_id']}-{k}"
            r=dict(request_id=key,candidate_id=j*8+k,rng=int(identity(key+"|sample")[:15],16),
                target_id=t["target_id"],target_system=t["system"],condition={"formation_energy_per_atom":e},
                model_gap_input=g,reference_gap=g,sampling_seed=int(identity(f"P141|paired|{seed}")[:15],16),
                training_seed=seed,draw_index=k,prompt=t["prompt"],prompt_sha256=t["prompt_sha256"],
                composition=t["composition"],atom_symbols=t["atom_symbols"],reconstruction_seed=int(identity(key+"|P96")[:8],16),
                stage="P141",method=mode)
            assert len(r["prompt"])<WINDOW
            r["tape_sha256"]=hashlib.sha256(stream(r).astype("<f8").tobytes()).hexdigest()
            yield r


def part(mode, checkpoint, targets, dest, device="cpu", treatment="", guard=None):
    torch.set_num_threads(1)
    m,g,c,weight=setup(device,mode,checkpoint)
    rows=list(specs(targets,checkpoint["seed"],mode,treatment))
    out=[]
    t0=perf_counter()
    count=Counter()
    model_type=ScopedScheduler if mode=="CURRENT_C2" else DualScheduler
    for ids in range(0,len(rows),16):
        s=model_type(m,g,c,device,trace=False)
        for r in rows[ids:ids+16]:s.submit_request(r)
        if device.startswith("cuda"):torch.cuda.synchronize()
        while s.waiting or s.active:
            if guard is not None and s.iteration%32==0:guard.check()
            s.schedule_iteration()
        if device.startswith("cuda"):torch.cuda.synchronize()
        z=s.collect_metrics()
        count["suffix_batch_forward"]+=len(z["iterations"])
        count["suffix_active_rows"]+=sum(a["physical_rows"] for a in z["iterations"])
        count["prefill_token_rows"]+=s.cache.prompt_row_tokens
        count["prefill_batch_forward"]+=1+max(len(r["prompt"]) for r in rows[ids:ids+16])
        for r in z["records"]:
            assert hashlib.sha256(stream(r).astype("<f8").tobytes()).hexdigest()==r["tape_sha256"]
            r.update(record_id=mode+":"+r["request_id"],policy=mode,checkpoint_sha256=weight)
            if r["terminal"]!="EOS_FINISHED" or r["readout_status"]!="OK":r["slices"]=""
            out.append(r)
        print(mode,len(out),round(perf_counter()-t0,2),flush=True)
    save(dest/(mode+"_outputs.json"),out)
    save(dest/(mode+"_receipt.json"),dict(arm=mode,weight=weight,device=device,counts=count,requests=len(out),
         wall_s=perf_counter()-t0,terminals=Counter(r["terminal"] for r in out)))


def parity(checkpoint,target):
    m,g,c,weight=setup("cpu","DUAL_CENTER",checkpoint)
    use=list(specs([target],42,"DUAL_CENTER"))[:1]
    s=DualScheduler(m,g,c,"cpu",trace=True)
    for r in use:s.submit_request(r)
    s.schedule_iteration()
    r=use[0];position=len(r["prompt"])
    key=(r["request_id"],position)
    z=s.trace[key][0]
    with torch.inference_mode():
        tokens=torch.tensor([[BOS]+r["prompt"]])
        p,h=inputs(use,g,"cpu")
        out=m(tokens,prop=p,sym=h)[0][0,-1].numpy()
    diff=float(abs(z-out).max())
    assert diff<1e-4, diff
    dest=SUB[141]/"B2_native_dual_equivalence.json"
    receipt=dict(max_abs_logit_error=diff,weight=weight,masks_and_transitions_source_unchanged=True,checked_position=position)
    if dest.exists():
        assert read(dest)==receipt
    else:save(dest,receipt)


@torch.inference_mode()
def response(checkpoint):
    import model141
    from prep116 import encode
    torch.set_num_threads(1)
    targets=read(MAN/"validation_targets.json")
    m,g,c,h=setup("cpu","DUAL_CENTER",checkpoint)
    parity(checkpoint,targets[0])
    by={}
    files={r["source_file"] for r in targets}
    for ff in files:
        for row in read(P[116]/ff)["data"]:
            if row["id"] in {r["target_id"] for r in targets}:
                by[row["id"]]=row["attributes"]
    output=[]
    role_names={"header":"header","atoms":"declaration","second":"endpoint","image":"periodic_image","edge":"edge_or_closure"}
    for t in targets:
        _,status,arr=encode((t["target_id"],by[t["target_id"]]))
        if status!="PASS":continue
        text,cif,system=arr
        assert identity(text)==t["reference_slices_sha256"]
        seq=sequence(text)
        a,b,cc,legal,s=event_ids(seq)
        y=torch.tensor(seq)
        x=torch.tensor([[BOS]+list(seq[:-1])]*5)
        props=torch.tensor([parameter(t,u) for u in (*PAIR_ARM,"DUAL_CENTER")],dtype=torch.float32)
        sym=torch.eye(7)[[SYSTEMS.index(system)]*len(props)]
        z=m(x,prop=props,sym=sym)[0]
        mask=torch.zeros((len(seq),len(vocab())),dtype=torch.bool)
        for j,l in enumerate(legal):mask[j,list(l)]=True
        probs=z.masked_fill(~mask,-torch.inf).softmax(-1).numpy()
        vals=z.masked_fill(~mask,-torch.inf).log_softmax(-1).gather(-1,y[None,:,None].expand(5,-1,-1))[...,0].numpy()
        for name,(a0,a1,b0,b1) in {"eform_axis":(0,2,1,3),"gap_axis":(0,1,2,3),"both":(0,3,0,3)}.items():
            tv=((abs(probs[a1]-probs[a0]).sum(1)+abs(probs[b1]-probs[b0]).sum(1))/4)
            ll=((vals[a1]-vals[a0])+(vals[b1]-vals[b0]))/2
            for role in ("header","atoms","second","image","edge","eos_position"):
                use=[j for j,tok in enumerate(seq) if tok==EOS] if role=="eos_position" else [j for j,r in enumerate(a) if r==role and seq[j]!=EOS]
                if not use:continue
                output.append(dict(target=t["target_id"],intervention=name,role=role_names.get(role,role),positions=len(use),
                     mean_TV=float(tv[use].mean()),delta_target_logp=float(ll[use].mean()),center_NLL=float(-vals[4,use].mean()),
                     eform_low=float(props[0,0]),eform_high=float(props[3,0]),gap_low=float(props[0,1]),gap_high=float(props[3,1])))
    table(SUB[141]/"paired_dual_condition_logits.csv",output)
    save(SUB[141]/"response_receipt.json",dict(true_dual_model_sha=h,targets=len({x["target"] for x in output}),
         forward_batches=len({x["target"] for x in output}),conditions_per_forward=5,phase_rows=len(output),device="cpu"))
    print("conditional probe complete",len(output),flush=True)


def run():
    CPU.mkdir()
    targets=read(MAN/"validation_targets.json")
    ident=dual_identity(42)
    save(MAN/"baseline_checkpoints.json",{"dual":[ident,*[dual_identity(s) for s in (43,44)]],
        "current_p116":p116_identity()["models"],"c2_path":str(P[30]/"src/mask30.py"),
        "c2_sha256":sha(P[30]/"src/mask30.py")})
    with ProcessPoolExecutor(max_workers=6) as pool:
        fs=[pool.submit(part,a,ident,targets,CPU) for a in DIAGNOSTIC_ARMS]
        for f in fs:f.result()


if __name__=="__main__":
    if sys.argv[1]=="response":response(dual_identity(42))
    elif sys.argv[1]=="generate":run()
