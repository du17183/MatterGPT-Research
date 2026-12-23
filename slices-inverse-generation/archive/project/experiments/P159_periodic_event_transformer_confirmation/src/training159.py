"""Compute-matched continuation and small mechanism/implementation probes."""
from collections import Counter
from math import cos, pi
from pathlib import Path
from time import perf_counter

import torch
import numpy as np
from torch.nn import functional as F
from tokenizers import Tokenizer
from tokenizers.models import BPE
from tokenizers.trainers import BpeTrainer

from core159 import ROOT,DATA,MAN,P153,P158,read,save,sha,table,gzip_rows,identity,csv_rows,SYSTEMS
from codecs153 import CHAR,EOS,VOC,NATIVE,PAD
from train_codec153 import ARCH,CodecGPT,arrays,batchitems,loss,val
from wide159 import make_model,initialize_wide,make_arrays,batch_wide

G=ROOT/"P159G_training_and_complexity"
H=ROOT/"P159H_algorithm_ablation"


def get_data():
    records=list(gzip_rows(P153/"data/codec_rows.jsonl.gz"))
    tr=[r for r in records if r["split"]=="Train"]
    va=sorted((r for r in records if r["split"]=="Validation"),key=lambda r:identity("N07_validation|"+r["id"]))[:512]
    historic=read(P153/"manifests/codec_training_data_identity.json")
    assert [r["id"] for r in va]==historic["val_id"]
    return tr,va


def std_bpe(tr,va,sizes=(256,383,511,768,1024,1536)):
    ns=list(range(NATIVE))
    total=[]
    ratio_mean=float(np.mean([len(r["units"]) for r in va]))
    strings=["".join(map(CHAR,r["tokens"][:-1])) for r in va]
    best=None
    for size in sizes:
        export=DATA/"statistical_codecs"
        export.mkdir(exist_ok=True)
        tok=Tokenizer(BPE())
        tok.train_from_iterator(("".join(map(CHAR,r["tokens"][:-1])) for r in tr),
            BpeTrainer(vocab_size=size,min_frequency=2,initial_alphabet=[CHAR(z) for z in ns],show_progress=False),length=len(tr))
        bpe=[tuple(ord(c)-0x500 for c in word) for word,j in sorted(tok.get_vocab().items(),key=lambda kv:kv[1])]+[(EOS,)]
        ids=[e.ids for e in tok.encode_batch(strings)]
        for record,q in zip(va,ids,strict=True):
            assert tuple(i for k in q for i in bpe[k])+(EOS,)==tuple(record["tokens"])
        w=np.array([len(x)+1 for x in ids])
        avg=float(w.mean())
        yy=(avg-ratio_mean)/ratio_mean
        record=dict(requested_capacity=size,active_with_eos=len(bpe),lossless=len(va),mean=avg,p50=np.median(w),p95=np.quantile(w,.95),
                    p99=np.quantile(w,.99),relative_vs_event=yy,original_embedding_compatible=len(bpe)<=510,
                    boundary_cut_note="BPE merge may straddle a crystal edge boundary")
        total.append(record)
        path=export/f"bpe_{size}.json"
        tok.save(str(path))
        save(export/f"bpe_{size}_spans.json",bpe)
        if len(bpe)<=510 and (best is None or abs(yy)<abs(best["relative_vs_event"])):
            best=record
    table(H/"P159H_Tokenizer_Grid_Results.csv",total)
    save(MAN/"statistical_tokenizer_match.json",dict(best_unchanged_arch=best,event_mean=ratio_mean,
        validation_rows=len(va),grid=total,quality_unmeasured=True))
    print(best,flush=True)


def forward_cost(b,l,fields,width):
    d=ARCH["width"]
    m=ARCH["layers"]
    f=ARCH["ff"]
    return 2*(m*(b*l*(4*d*d+2*d*f)+2*b*l*l*d)+(b*l+2*fields)*d*width)


def controlled_loss(m,batch,width,kind,profile=False,ablate=False,padding=PAD):
    rf=torch.profiler.record_function if profile else lambda name: __import__("contextlib").nullcontext()
    x,y,c,s,ns,nr=batch
    with rf("backbone"):
        h,_=m(x,m.encode_condition(c,s))
    a,b,k=y.unbind(-1)
    with rf("primary_head"):
        z=m.distribution(h,width)
    with rf("primary_cross_entropy"):
        base=F.cross_entropy(z.float().flatten(0,1),a.flatten(),ignore_index=padding,reduction="sum")
    if kind=="event":
        with rf("event_indices"):
            valid=b!=PAD
            v=h[valid]
            u=a[valid]
            bs=b[valid]
            ks=k[valid]
        with rf("event_field_predictions"):
            s1=torch.roll(v,64,-1) if ablate else m.substate(v,u,1)
            zz=m.distribution(s1,width)
            s2=torch.roll(v,128,-1) if ablate else m.substate(s1,bs,2)
            zzz=m.distribution(s2,width)
        with rf("event_field_cross_entropy"):
            base+=F.cross_entropy(zz.float(),bs,reduction="sum")+F.cross_entropy(zzz.float(),ks,reduction="sum")
    return base/nr


def profiler(device,g):
    tr,_=get_data()
    order=np.argsort([len(x["tokens"]) for x in tr[:2048]],kind="stable")
    paired=[order[i:i+64] for i in (0,320,640,960,1280,1600,1920)]
    dest=DATA/("training_profile_"+device)
    dest.mkdir()
    ids=read(MAN/"frozen_baselines.json")
    sts=[]
    caps=[]
    stubs=[]
    for arm in ("B1","B3"):
        kind=ids[arm]["kind"]
        width=len(read(P153/"N07_hierarchical_periodic_tokenizer/bpe_expansions.json")) if kind=="bpe" else NATIVE
        a=arrays(tr[:2048],kind)
        for mode in ("historical","no_diagnostic_sync"):
            m=CodecGPT().to(device)
            assert sha(ids[arm]["path"])==ids[arm]["sha256"]
            m.load_state_dict(torch.load(ids[arm]["path"],map_location="cpu",weights_only=True)["model"],strict=True)
            optimizer=torch.optim.AdamW(m.parameters(),lr=0.,betas=(.9,.95),weight_decay=.01)
            if device=="cuda":torch.cuda.reset_peak_memory_stats()
            autocast=(lambda:torch.autocast("cuda",torch.bfloat16)) if device=="cuda" else (lambda:__import__("contextlib").nullcontext())
            sync=(lambda:torch.cuda.synchronize()) if device=="cuda" else (lambda:None)
            def step(index,in_profile):
                rf=torch.profiler.record_function if in_profile else lambda name:__import__("contextlib").nullcontext()
                sync()
                start=perf_counter()
                with rf("batch_copy"):
                    item=batchitems(a,index,kind,width,device)
                with rf("optimizer_zero"):
                    optimizer.zero_grad(set_to_none=True)
                with autocast():
                    if mode=="historical":
                        with rf("historic_loss_with_live_scalar_diagnostics"):
                            y,z=loss(m,item,width,kind)
                    else:
                        y=controlled_loss(m,item,width,kind,profile=in_profile)
                with rf("backward"):y.backward()
                with rf("grad_clip"):
                    norm=torch.nn.utils.clip_grad_norm_(m.parameters(),1,error_if_nonfinite=True)
                    if mode=="historical":float(norm)
                with rf("optimizer_step"):optimizer.step()
                sync()
                elapsed=perf_counter()-start
                return elapsed,item[0].shape
            _=step(paired[2],False)
            _=step(paired[3],False)
            for n in range(5):
                for index in paired:
                    g.check()
                    elapsed,b=step(index,False)
                    sts.append(dict(device=device,arm=arm,kind=kind,loop=mode,repeat=n,batch=b[0],positions=b[1],
                                    original=len(index),wall_s=elapsed))
            activity=[torch.profiler.ProfilerActivity.CPU]
            if device=="cuda":activity.append(torch.profiler.ProfilerActivity.CUDA)
            with torch.profiler.profile(activities=activity,record_shapes=True) as p:
                for index in paired[:3]: step(index,True)
            p.export_chrome_trace(str(dest/f"{arm}_{mode}.json"))
            for a0 in p.key_averages():
                caps.append(dict(device=device,arm=arm,mode=mode,op=a0.key,count=a0.count,
                                 self_cpu_us=a0.self_cpu_time_total,cpu_us=a0.cpu_time_total,
                                 self_device_us=getattr(a0,"self_device_time_total",0),device_us=getattr(a0,"device_time_total",0)))
            stubs.append(dict(arm=arm,mode=mode,device=device,
                       peak_allocated_bytes=torch.cuda.max_memory_allocated() if device=="cuda" else None,
                       peak_reserved_bytes=torch.cuda.max_memory_reserved() if device=="cuda" else None))
            torch.cuda.empty_cache() if device=="cuda" else None
            del m,optimizer
    table(dest/"normal_timing.csv",sts)
    table(dest/"profile_events.csv",caps)
    table(dest/"memory.csv",stubs)


def fit_B4(g):
    assert (MAN/"frozen_baselines.json").exists()
    ids=read(MAN/"frozen_baselines.json")
    cfg=ids["B1"]
    event=ids["B3"]
    more=event["initial_update_wall_sum"]+event["extra_train_wall_s"]-cfg["initial_update_wall_sum"]-cfg["extra_train_wall_s"]
    assert 0<more<100
    tr,va=get_data()
    width=len(read(P153/"N07_hierarchical_periodic_tokenizer/bpe_expansions.json"))
    d=arrays(tr,"bpe")
    m=CodecGPT().cuda()
    z=torch.load(cfg["path"],map_location="cpu",weights_only=True)
    m.load_state_dict(z["model"],strict=True)
    opt=torch.optim.AdamW(m.parameters(),betas=(.9,.95),weight_decay=.01)
    opt.load_state_dict(z["optimizer"])
    rng=np.random.default_rng(1580155)
    for _ in range(16):rng.permutation(len(tr))
    exposure=tokens=cumulative_flops=0
    t=perf_counter()
    step=0
    while perf_counter()-t<more:
        x=rng.permutation(len(tr))
        for k in range(0,len(x),768):
            v=x[k:k+768]
            v=v[np.argsort(d[-1][v],kind="stable")]
            for j in range(0,len(v),64):
                if step%24==0:g.check()
                ix=v[j:j+64]
                b=batchitems(d,ix,"bpe",width,"cuda")
                opt.zero_grad(set_to_none=True)
                with torch.autocast("cuda",torch.bfloat16):
                    y,_=loss(m,b,width,"bpe")
                y.backward()
                torch.nn.utils.clip_grad_norm_(m.parameters(),1,error_if_nonfinite=True)
                opt.step()
                torch.cuda.synchronize()
                step+=1
                exposure+=len(ix)
                tokens+=b[-1]
                cumulative_flops+=3*forward_cost(*b[0].shape[:2],0,width)
                if perf_counter()-t>=more:break
            else:continue
            break
    dt=perf_counter()-t
    p=DATA/"B4_wall_matched.pt"
    assert not p.exists()
    torch.save(dict(arm="bpe",arch=ARCH,model=m.state_dict(),optimizer=opt.state_dict(),step=step),p)
    b=cfg|dict(path=str(p),sha256=sha(p),name="BPE wall-budget matched",matched_host=g.lk["host"],
               matched_prior_training_wall_delta=more,matched_actual_extra_s=dt,
               extra_train_wall_s=cfg["extra_train_wall_s"]+dt,extra_optimizer_steps=cfg["extra_optimizer_steps"]+step,
               extra_raw_token_exposure=cfg["extra_raw_token_exposure"]+tokens,
               extra_structure_exposure=cfg["extra_structure_exposure"]+exposure,
               estimated_extra_train_flops=cfg["estimated_extra_train_flops"]+cumulative_flops,
               match_fraction=(dt-more)/(event["initial_update_wall_sum"]+event["extra_train_wall_s"]))
    assert abs(b["match_fraction"])<=.05
    save(MAN/"B4_frozen_weight.json",b)
    save(DATA/"B4_validation.json",val(m,arrays(va,"bpe"),width,"bpe"))


def fit_mechanism(g,arm):
    assert arm in ("B5","BW")
    tr,va=get_data()
    if arm=="BW":
        x=min(read(MAN/"statistical_tokenizer_match.json")["grid"],key=lambda x:abs(x["relative_vs_event"]))
        n=x["requested_capacity"]
        root=DATA/"statistical_codecs"
        tokenizer=root/f"bpe_{n}.json"
        expansion=root/f"bpe_{n}_spans.json"
        engine=Tokenizer.from_file(str(tokenizer))
        width=len(read(expansion))
        for r in tr+va:
            r["bpe"]=engine.encode("".join(map(CHAR,r["tokens"][:-1]))).ids+[width-1]
        kind="bpe"
    else:
        tokenizer=expansion=None
        width=NATIVE
        kind="event"
    raw_store=P153/"data/codec_training"/kind/"initial.pt"
    wide=width>510
    pad=width+1 if wide else PAD
    m=make_model({"embedding_rows":width+2 if wide else VOC}).cuda()
    if wide:
        initialize_wide(m,raw_store,153740)
        d=make_arrays(tr,pad,SYSTEMS)
    else:
        m.load_state_dict(torch.load(raw_store,map_location="cpu",weights_only=True),strict=True)
        d=arrays(tr,kind)
    count=0
    t=perf_counter()
    extras=[]
    for phase,num,seed in ((0,8,153740),(1,16,1580155)):
        rng=np.random.default_rng(seed)
        opt=torch.optim.AdamW(m.parameters(),lr=.0006,betas=(.9,.95),weight_decay=.01)
        step=0
        for ep in range(num):
            g.check()
            order=rng.permutation(len(tr))
            for k in range(0,len(order),768):
                p=order[k:k+768]
                p=p[np.argsort(d[-1][p],kind="stable")]
                for j in range(0,len(p),64):
                    if step%24==0:g.check()
                    ix=p[j:j+64]
                    bb=batch_wide(d,ix,pad,"cuda") if wide else batchitems(d,ix,kind,width,"cuda")
                    opt.zero_grad(set_to_none=True)
                    step+=1
                    opt.param_groups[0]["lr"]=.0006*min(1.,step/80)*(.15+.85*.5*(1+cos(pi*ep/num)))
                    with torch.autocast("cuda",torch.bfloat16):
                        y=controlled_loss(m,bb,width,kind,ablate=(arm=="B5"),padding=pad)
                    y.backward()
                    torch.nn.utils.clip_grad_norm_(m.parameters(),1,error_if_nonfinite=True)
                    opt.step()
                    torch.cuda.synchronize()
                    count+=len(ix)
            extras.append(dict(phase=phase,epoch=ep+1,steps=step,exposure=count,wall_s=perf_counter()-t))
    final=DATA/(arm+"_mechanism.pt")
    assert not final.exists()
    torch.save(dict(arm=kind,arch=ARCH,model=m.state_dict()),final)
    table(DATA/(arm+"_learning.csv"),extras)
    obj=dict(path=str(final),sha256=sha(final),name=arm,kind=kind,independent_field_head=(arm=="B5"),parameters=sum(p.numel() for p in m.parameters()),
             architecture=ARCH,train_wall_s=perf_counter()-t,exposure=count,initial_weight_sha=sha(raw_store))
    if tokenizer:obj.update(tokenizer=str(tokenizer),expansions=str(expansion),tokenizer_sha=sha(tokenizer),spans_sha=sha(expansion),embedding_rows=width+2 if wide else VOC,pad_id=pad,bos_id=pad-1,compression_reference=x)
    save(MAN/f"{arm}_frozen_weight.json",obj)
