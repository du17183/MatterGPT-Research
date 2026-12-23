"""Matched data tapes, mapped initial tokens, budget checkpoints and actual GPU accounting."""
from collections import defaultdict
from math import cos,pi
import json,sys
from time import perf_counter
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from core159 import *
from prep import corpus
from codecs153 import NATIVE,PAD,VOC,EOS
from train_codec153 import ARCH,CodecGPT,arrays,batchitems
from wide159 import make_arrays,batch_wide,make_model
from resources import guard

EPOCH=24
SEEDS=(159501,159502)
CROOT=P153/"N07_hierarchical_periodic_tokenizer"

def second_state(m,h,u,v,which):
    if which in ("A1","A2"):
        return torch.roll(h,64,-1)
    if which=="A5":
        return m.substate(h,torch.full_like(u,VOC-2),1)
    return m.substate(h,u,1)

def third_state(m,h,u,v,mode):
    if mode in ("A1","A3"):return torch.roll(h,128,-1)
    if mode=="A5":
        q=torch.full_like(u,VOC-2)
        return m.substate(m.substate(h,q,1),q,2)
    return m.substate(m.substate(h,u,1),v,2)

def emissions(m,z,u,v,n,mode):
    if mode=="A4":
        hu=m.substate(z,u,1)
        return (m.distribution(m.substate(hu,n,2),NATIVE),m.distribution(hu,NATIVE))
    return m.distribution(second_state(m,z,u,v,mode),NATIVE),m.distribution(third_state(m,z,u,v,mode),NATIVE)

def init_model(meta,seed):
    torch.manual_seed(seed)
    base=CodecGPT()
    shared=[v for k,v in base.state_dict().items() if k!="token.weight"]
    ids=identity("|".join(__import__("hashlib").sha256(x.numpy().tobytes()).hexdigest() for x in shared))
    count=meta["embedding_rows"]
    old=base.token.weight.detach().clone()
    if count!=VOC:base=make_model(meta)
    weights=base.state_dict()
    torch.manual_seed(seed+1)
    with torch.no_grad():
        if count!=VOC:
            torch.manual_seed(seed)
            same=CodecGPT().state_dict()
            for k in weights:
                if k!="token.weight":weights[k].copy_(same[k])
        if meta["kind"]=="bpe":
            r=np.random.default_rng(seed+210489)
            w=torch.from_numpy(r.normal(0,.02,size=(count,ARCH["width"])).astype(np.float32))
            for i,s in enumerate(meta["span_map"]):
                if len(s)==1:w[i]=old[s[0]]
            w[meta["bos_id"]]=old[VOC-2]
            w[meta["pad_id"]]=0
            weights["token.weight"].copy_(w)
        for z in weights.values():assert torch.isfinite(z).all()
    return base,ids

def setup(arm,tr,va):
    if arm.startswith("A") or arm=="E2":
        cfg=dict(kind="event",vocab=NATIVE,embedding_rows=VOC,pad_id=PAD,bos_id=VOC-2,
            field_mode="A0" if arm=="E2" else arm,tokenizer=str(P153/"src/codecs153.py"),expansions=None,
            span_map=[],initialization="native rows share identity, scratch")
        x,y=arrays(tr,"event"),arrays(va,"event")
    else:
        if arm=="BW":
            c=read(MAN/"compression.json")
            tok,sp=c["tokenizer"],c["spans"]
            bpe=read(DATA/"tokenizers/selected_ids.json")
            aa,bb=[[r|{"bpe":bpe[r["id"]]} for r in s] for s in (tr,va)]
        else:
            tok,sp=CROOT/"bpe_tokenizer.json",CROOT/"bpe_expansions.json"
            aa,bb=tr,va
        spans=read(sp)
        k=len(spans)
        count=max(VOC,k+2)
        cfg=dict(kind="bpe",vocab=k,embedding_rows=count,pad_id=count-1,bos_id=count-2,field_mode=None,
                 tokenizer=str(tok),expansions=str(sp),span_map=spans,
                 initialization="scratch tied table, native singleton mapped, statistical merges independently drawn")
        x,y=make_arrays(aa,count-1,SYSTEMS),make_arrays(bb,count-1,SYSTEMS)
    return cfg,x,y

def batch(cfg,ts,ix,dev):
    return batch_wide(ts,ix,cfg["pad_id"],dev)

def objective(model,it,cfg,diagnostic=False):
    x,y,p,s,enc,raw=it
    h,_=model(x,model.encode_condition(p,s))
    a,b,n=y.unbind(-1)
    z=model.distribution(h,cfg["vocab"])
    primary=F.cross_entropy(z.float().flatten(0,1),a.flatten(),ignore_index=cfg["pad_id"],reduction="sum")
    statistics=[]
    if cfg["kind"]=="event":
        q=b!=cfg["pad_id"]
        v,w=emissions(model,h[q],a[q],b[q],n[q],cfg["field_mode"])
        lv=F.cross_entropy(v.float(),b[q],reduction="sum")
        lw=F.cross_entropy(w.float(),n[q],reduction="sum")
        if diagnostic:
            c1=z[q].argmax(-1)==a[q]
            c2=v.argmax(-1)==b[q]
            c3=w.argmax(-1)==n[q]
            statistics=[float(j) for j in (q.sum(),c1.sum(),c2.sum(),c3.sum(),(c1&c2&c3).sum(),primary,lv,lw)]
        primary=primary+lv+lw
    if diagnostic and not statistics:statistics=[0]*5+[float(primary),0,0]
    return primary/raw,statistics

@torch.inference_mode()
def validation(m,d,cfg,dev):
    m.eval()
    buf=np.zeros(8)
    total=0
    seq=len(d[0])
    for j in range(0,seq,64):
        k=batch(cfg,d,np.arange(j,min(j+64,seq)),dev)
        obj,b=objective(m,k,cfg,True)
        total+=k[-1]
        buf+=b
    return dict(n=seq,raw_words=total,validation_raw_nll=buf[5:].sum()/total,validation_sequence_nll=buf[5:].sum()/seq,
        edges=int(buf[0]),f1_acc=buf[1]/buf[0] if buf[0] else None,f2_acc=buf[2]/buf[0] if buf[0] else None,
        f3_acc=buf[3]/buf[0] if buf[0] else None,joint_event_acc=buf[4]/buf[0] if buf[0] else None,
        edge_v_nll=buf[6]/buf[0] if buf[0] else None,edge_n_nll=buf[7]/buf[0] if buf[0] else None)

def make_tape(native_lengths,seed,epochs):
    rng=np.random.default_rng(seed)
    for ep in range(1,epochs+1):
        z=rng.permutation(len(native_lengths))
        for k in range(0,len(z),768):
            u=z[k:k+768]
            u=u[np.argsort(native_lengths[u],kind="stable")]
            for j in range(0,len(u),64):
                yield ep,u[j:j+64]

def cost(cfg,ts,ed,ix,params):
    l=int(ts[3][ix].max()); b=len(ix)
    width=cfg["vocab"]
    d=ARCH["width"];m=ARCH["layers"];ff=ARCH["ff"]
    ne=int(ed[ix].sum()) if cfg["kind"]=="event" else 0
    f=2*(m*(b*l*(4*d*d+2*d*ff)+2*b*l*l*d)+(b*l+2*ne)*d*width)
    return int(f),int(2*f),int(params*15)

def plan(seed,tr,arms):
    tape=list(make_tape(np.asarray([len(x["tokens"]) for x in tr]),seed,52))
    ep24=next(i for i,(e,x) in enumerate(tape) if e==EPOCH+1)
    sums={}
    d={}; weights={}
    edges=np.asarray([x["edges"] for x in tr])
    for arm,(cfg,tr0,va0) in arms.items():
        mo,init=init_model(cfg,seed)
        n=sum(p.numel() for p in mo.parameters())
        c=np.cumsum([sum(cost(cfg,tr0,edges,i,n)) for _,i in tape])
        sums[arm]=c
        d[arm]={"parameters":n,"shared_init_sha":init}
    for a,c in sums.items():
        d[a]["eqexp_step"]=ep24
        d[a]["eqexp_compute"]=int(c[ep24-1])
        d[a]["match_event_step"]=int(np.argmin(abs(c-sums["E2"][ep24-1])))+1
        d[a]["match_bpe_step"]=int(np.argmin(abs(c-sums["E1"][ep24-1])))+1
    return tape,edges,d

def payload(cfg):
    j={k:v for k,v in cfg.items() if k!="span_map"}
    j.update(tokenizer_sha256=sha(cfg["tokenizer"]),
             expansions_sha256=sha(cfg["expansions"]) if cfg["expansions"] else None,architecture=ARCH,
             total_embedding_parameters=cfg["embedding_rows"]*ARCH["width"],output_head_extra_parameters=0)
    return j

def fit(seed,name,info,tape,ed,steps,g):
    cfg,ar,vr=info
    p=DATA/"training"/str(seed)/name
    p.mkdir(parents=True)
    mo,init=init_model(cfg,seed)
    assert init==steps["shared_init_sha"]
    params=steps["parameters"]
    mo.cuda()
    opt=torch.optim.AdamW(mo.parameters(),lr=.0006,betas=(.9,.95),weight_decay=.01)
    m=payload(cfg)
    torch.save({"model":mo.state_dict(),"arch":ARCH},p/"initial.pt")
    m.update(shared_init_sha=init,initial_weight_sha=sha(p/"initial.pt"),seed=seed,arm=name,**{k:v for k,v in steps.items() if k!="shared_init_sha"})
    save(p/"config.json",m)
    epmax=max(steps["eqexp_step"],steps["match_bpe_step"]) if name=="E2" else max(steps["eqexp_step"],steps["match_event_step"])
    if name not in ("E1","E2","BW"):epmax=steps["eqexp_step"]
    trigger={steps["eqexp_step"]:"same_exposure"}
    if name in ("E1","E2","BW"):
        trigger.update({steps["match_bpe_step"] if name=="E2" else steps["match_event_step"]:"same_compute"})
    total=defaultdict(float)
    out=[]
    best=float("inf")
    bestrow=None
    weight_paths={}
    start=perf_counter()
    torch.cuda.reset_peak_memory_stats()
    begin_event,end_event=(torch.cuda.Event(enable_timing=True) for i in (0,1))
    with (p/"updates.jsonl").open("x",buffering=1) as w:
        for k,(ep,ix) in enumerate(tape[:epmax],1):
            if k%64==1:g.check()
            mo.train()
            b=batch(cfg,ar,ix,"cuda")
            start_step=perf_counter()
            begin_event.record()
            opt.zero_grad(set_to_none=True)
            lr=.0006*min(1.,k/80)*(.15+.85*.5*(1+cos(pi*min(ep-1,24)/24)))
            opt.param_groups[0]["lr"]=lr
            with torch.autocast("cuda",torch.bfloat16):
                obj,_=objective(mo,b,cfg)
            obj.backward()
            gn=torch.nn.utils.clip_grad_norm_(mo.parameters(),1,error_if_nonfinite=True)
            opt.step()
            end_event.record()
            end_event.synchronize()
            secs=perf_counter()-start_step
            val=float(obj.detach())
            f,bw,o=cost(cfg,ar,ed,ix,params)
            total["forward_flops"]+=f;total["backward_flops"]+=bw;total["optimizer_flops"]+=o
            total["exposures"]+=len(ix);total["raw_tokens"]+=b[-1];total["encoded_tokens"]+=b[-2]
            total["loop_s"]+=secs
            total["cuda_event_s"]+=begin_event.elapsed_time(end_event)/1000
            total["updates"]+=1
            w.write(json.dumps(dict(step=k,ep=ep,loss=val,lr=lr,structures=len(ix),raw=b[-1],encoded=b[-2],
                       forward_flops=f,backward_flops=bw,optimizer_flops=o,loop_s=secs),allow_nan=False)+"\n")
            epoch_end=k==epmax or tape[k][0]!=ep
            if k in trigger or epoch_end and (ep in (1,4,8,12,16,20,24,28,32,36,40,44,48,52) or k==epmax):
                j=validation(mo,vr,cfg,"cuda")
                row=dict(seed=seed,arm=name,epoch=ep,train_loss_last=val,**dict(total),**j)
                row.update(peak_allocated_bytes=torch.cuda.max_memory_allocated(),peak_reserved_bytes=torch.cuda.max_memory_reserved(),
                     reported_peak_scope="max since arm reset",cumulative_compute=sum(total[k] for k in ("forward_flops","backward_flops","optimizer_flops")))
                fname=p/f"step_{k:05d}.pt"
                torch.save({"model":mo.state_dict(),"arch":ARCH,"step":k,"seed":seed},fname)
                row.update(path=str(fname),sha256=sha(fname))
                out.append(row)
                print(seed,name,ep,k,round(row["validation_sequence_nll"],2),round(perf_counter()-start,1),flush=True)
                if j["validation_sequence_nll"]<best:
                    best=j["validation_sequence_nll"];bestrow=row
                if k in trigger:weight_paths[trigger[k]]=m|row
                if k==steps["eqexp_step"]:weight_paths["same_exposure"]=m|row
    table(p/"curve.csv",out)
    weight_paths["best_validation"]=m|bestrow
    save(p/"weights.json",weight_paths)
    del mo,opt
    torch.cuda.empty_cache()
    return weight_paths

def main(task,lease):
    g=guard(lease)
    tr,va=corpus()
    want={"S1":("E1","E2"),"S2":("BW",),"S3":("A1","A2","A3","A4","A5")}[task]
    needed=tuple(sorted(set(want)|{"E1","E2"}))
    a={k:setup(k,tr,va) for k in needed}
    for seed in SEEDS:
        tape,ed,p=plan(seed,tr,a)
        save(MAN/f"{task}_{seed}_training_plan.json",p)
        for name in want:
            fit(seed,name,a[name],tape,ed,p[name],g)

if __name__=="__main__":
    main(*sys.argv[1:])
