"""Fixed-precision N07/BPE inference with common paired tapes and C2 transitions."""
from collections import Counter
from contextlib import nullcontext
from pathlib import Path
from time import perf_counter
import torch
import numpy as np

from core159 import ROOT,P153,P158,MAN,P,INIT,DATA,identity,read,save,sha,csv_rows,table,SYSTEMS
from codecs153 import C2,CHAR,EOS,INDEX,NATIVE,PAD,TOKENS,VOC,WINDOW
from train_codec153 import ARCH,CodecGPT
from wide159 import make_model
from encoding159 import advance,independent_copy
from sample_codec153 import sample,tree
from mask30 import Masks,Prefix
from infer146 import request
from request_state_manager import stream
from tokenizers import Tokenizer
from fields import order_132
from fit import second_state,third_state


def identities():
    old=P153/"data/codec_training"
    added=P158/"data/extended_codec"
    cfg={}
    hist=dict(read(P[116]/"manifests/experiment_lock.json")["models"][0])
    cfg["B0"]=dict(path=hist["path"],sha256=hist["sha256"],name="P93 MLE/B2",kind="native_mle")
    for a,arm,e in (("B1","bpe","16"),("B2","event","00"),("B3","event","16")):
        info=list(csv_rows(added/(arm+"_learning.csv")))
        end=next(r for r in info if int(r["additional_epochs"])==int(e))
        base=read(old/arm/"receipt.json")
        past_updates=list(__import__("json").loads(x) for x in (old/arm/"updates.jsonl").open())
        end_params=base["params"]
        cfg[a]=dict(path=end["checkpoint"],sha256=end["checkpoint_sha256"],name=f"{arm} P158 +{e}",
            kind=arm,parameters=end_params,architecture=ARCH,original_weight_sha256=base["initialized"],
            manifest_sha256=sha(P153/"manifests/codec_training_data_identity.json"),
            initial_seed=base["train_seed"],initial_optimizer_steps=len(past_updates),extra_optimizer_steps=int(end["steps"]),
            initial_raw_token_exposure=base["true_native_units"],extra_raw_token_exposure=int(end["raw_tokens"]),
            initial_structure_exposure=base["structures_exposed"],extra_structure_exposure=int(end["exposure"]),
            initial_update_wall_sum=sum(x["gpu_loop_s"] for x in past_updates),
            extra_train_wall_s=float(end["train_wall_s"]),estimated_extra_train_flops=int(end["estimated_train_flops"]))
    for arm in ("B4","B5","BW"):
        path=MAN/f"{arm}_frozen_weight.json"
        if path.is_file():
            cfg[arm]=read(path)
    for data in cfg.values():
        assert sha(data["path"])==data["sha256"],data["path"]
    return cfg


class BPEActions:
    def __init__(self,spans,masks,should_cache=True):
        self.trie=tree(spans)
        self.masks=masks
        self.memo={}
        self.should_cache=should_cache
        self.spans=spans

    def choices(self,s,left,forced):
        key=(self.masks.keys(s),left,forced)
        if self.should_cache and key in self.memo:return self.memo[key]
        out=[]
        def visit(at,st,n,top):
            if None in at:out.append(at[None])
            if n<=0:return
            nxt=set(self.masks.allowed_ids(st,n))
            if top and forced is not None:nxt.intersection_update((forced,))
            for tok in nxt&at.keys():
                if tok==EOS and None not in at[tok]:continue
                copy=independent_copy(st)
                copy.append(TOKENS[tok])
                visit(at[tok],copy,n-1,False)
        visit(self.trie,s,left,True)
        if self.should_cache:
            if len(self.memo)>50000:self.memo.clear()
            self.memo[key]=tuple(out)
        return out


def specs(targets,draws,arm,scope):
    for i,t in enumerate(targets):
        for d in range(draws):
            q=request(t,scope,arm,"center",d,i*draws+d)
            q["training_seed"]=153740 if arm!="B0" else 9301
            yield q


class NullGuard:
    def check(self):return None


def measure_scope(enabled,name,device):
    return torch.profiler.record_function(name) if enabled else nullcontext()


@torch.inference_mode()
def decode_batch(m,arm,q,info,device,guard,actions,tokenizer,spans,diagnostic=False,compact=False):
    """Run one static batch of same-prompt rows; gold structure suffix never read."""
    sync=(lambda:torch.cuda.synchronize()) if device=="cuda" else (lambda:None)
    stamp=(lambda:torch.cuda.Event(enable_timing=True)) if device=="cuda" and diagnostic else None
    marks=[]
    sync()
    t0=perf_counter()
    totals=Counter()
    vectors=[]
    masks=Masks(C2) if actions is None else actions.masks
    prompt=q[0]["prompt"]
    seed_vocab=C2.stoi["0"]
    assert prompt[-1]==seed_vocab and all(r["prompt"]==prompt for r in q)
    raw_prompt=prompt[:-1]
    root=advance(Prefix(C2),masks,raw_prompt,WINDOW)
    assert root is not None and root.phase=="atoms"
    all_size=len(q)
    pad_id=info.get("pad_id",PAD)
    bos_id=info.get("bos_id",VOC-2)
    states=[independent_copy(root) for _ in q]
    rows=[list(raw_prompt) for _ in q]
    tapes=[stream(r) for r in q]
    done=[""]*all_size
    sampled=[0]*all_size
    committed_edges=[0]*all_size
    started_edges=[0]*all_size
    units=[[] for _ in q]
    pa=torch.as_tensor([[r["condition"]["formation_energy_per_atom"],r["model_gap_input"]] for r in q],device=device,dtype=torch.float32)
    sym=torch.as_tensor([SYSTEMS.index(r["target_system"]) for r in q],device=device,dtype=torch.long)
    cond=m.encode_condition(pa,sym)
    if arm=="bpe":
        zs=tokenizer.encode("".join(map(CHAR,raw_prompt))).ids
        assert [v for j in zs for v in spans[j]]==raw_prompt
        width=len(spans)
    else:
        zs=list(raw_prompt)
        width=NATIVE
    totals["cpu_prepare_s"]=perf_counter()-t0
    cache=None
    live_ids=list(range(all_size))
    pre=perf_counter()
    phase_events=[torch.cuda.Event(enable_timing=True) for _ in range(3)] if device=="cuda" else []
    if phase_events:phase_events[0].record()
    def pass_model(unit,cond,cache,pos,name):
        before=perf_counter()
        if stamp:
            x,y=stamp(),stamp()
            x.record()
        with measure_scope(diagnostic,name,device):
            h,kv=m(unit,cond,cache,pos,True)
        if stamp:
            y.record()
            marks.append((name,x,y))
        if diagnostic:totals[name+"_launch_s"]+=perf_counter()-before
        mem=sum(x.numel()*x.element_size() for block in kv for x in block)
        totals["kv_peak_bytes"]=max(totals["kv_peak_bytes"],mem)
        return h,kv
    for offset,w in enumerate([bos_id]+zs):
        x=torch.as_tensor([[[w,pad_id,pad_id]]]*all_size,dtype=torch.long,device=device)
        h,cache=pass_model(x,cond,cache,offset,"prefill")
    pos=len(zs)+1
    totals["prefill_steps"]=pos
    totals["suffix_dense_rows"]=0
    if diagnostic:sync()
    totals["prefill_host_s"]=perf_counter()-pre
    if phase_events:phase_events[1].record()
    before=perf_counter()
    while not all(done) and pos<=WINDOW:
        if pos%48==0:
            guard_timer=perf_counter()
            guard.check()
            totals["resource_guard_s"]+=perf_counter()-guard_timer
        s0=perf_counter()
        with measure_scope(diagnostic,"main_head",device):
            current=m.distribution(h[:,0],width).cpu().numpy()
        z=np.zeros((all_size,width),dtype=current.dtype)
        z[live_ids]=current
        totals["main_head_plus_sync_s"]+=perf_counter()-s0
        if not np.isfinite(z).all():raise FloatingPointError("Invalid primary logits")
        inp=np.full((all_size,3),pad_id,dtype=np.int64)
        inp[:,0]=bos_id
        expand={}
        inter={}
        for j,r in enumerate(states):
            if done[j]:continue
            mark=perf_counter()
            remaining=WINDOW-len(rows[j])
            legal=masks.allowed_ids(r,remaining)
            forced=seed_vocab if not sampled[j] else None
            if arm=="bpe":
                labels=actions.choices(r,remaining,forced)
            else:
                labels=(forced,) if forced is not None and forced in legal else legal
            totals["C2_lookup_expand_support_s"]+=perf_counter()-mark
            if not labels:
                done[j]="DEAD_PREFIX"
                continue
            mark=perf_counter()
            drawn=sample(z[j],labels,float(tapes[j][len(rows[j])]))
            totals["tape_sampling_s"]+=perf_counter()-mark
            mark=perf_counter()
            words=list(spans[drawn]) if arm=="bpe" else [drawn]
            totals["explicit_token_expand_s"]+=perf_counter()-mark
            mark=perf_counter()
            res=advance(r,masks,words,remaining)
            totals["C2_commit_first_or_BPE_span_s"]+=perf_counter()-mark
            if res is None:raise AssertionError((q[j]["request_id"],pos,"C2 expansion mismatch"))
            inp[j,0]=drawn
            expand[j]=words
            states[j]=res
            if arm=="event" and drawn in INDEX and r.phase in ("atoms","edge"):
                inter[j]=res
                started_edges[j]+=1
        if inter:
            mark=perf_counter()
            sub=list(inter)
            f=h[[live_ids.index(i) for i in sub],0]
            a=torch.as_tensor(inp[sub,0],device=device)
            mode=info.get("field_mode") or "A0"
            if mode=="A4":
                vals=order_132(m,f,a,width,sub,states,rows,masks,tapes,device)
                for j in sub:
                    if j not in vals:
                        done[j]="DEAD_EVENT_REORDER"
                        continue
                    v,n,q1=vals[j]
                    inp[j,1:]=v,n
                    states[j]=q1
                    expand[j].extend((v,n))
                totals["field_second_rows"]+=len(sub)
                totals["field_image_rows"]+=len(vals)
            else:
                state1=second_state(m,f,a,None,mode)
                f2=m.distribution(state1,width).cpu().numpy()
                if not np.isfinite(f2).all():raise FloatingPointError("Invalid second-field logits")
                v={}
                for k,j in enumerate(sub):
                    off=len(rows[j])+1
                    legal=masks.allowed_ids(states[j],WINDOW-off)
                    if not legal:
                        done[j]="DEAD_EVENT_SECOND"
                        continue
                    b=sample(f2[k],legal,float(tapes[j][off]))
                    states[j].append(TOKENS[b])
                    v[j]=b
                    inp[j,1]=b
                    expand[j].append(b)
                if v:
                    active=[k for k,j in enumerate(sub) if j in v]
                    arg=torch.as_tensor([v[sub[x]] for x in active],device=device)
                    hh=third_state(m,f[active],a[active],arg,mode)
                    f3=m.distribution(hh,width).cpu().numpy()
                    if not np.isfinite(f3).all():raise FloatingPointError("Invalid image logits")
                    for k,ii in enumerate(active):
                        j=sub[ii]
                        off=len(rows[j])+2
                        legal=masks.allowed_ids(states[j],WINDOW-off)
                        if not legal:
                            done[j]="DEAD_EVENT_IMAGE"
                            continue
                        c=sample(f3[k],legal,float(tapes[j][off]))
                        states[j].append(TOKENS[c])
                        inp[j,2]=c
                        expand[j].append(c)
                totals["field_second_rows"]+=len(sub)
                totals["field_image_rows"]+=len(v)
            totals["field_lookup_sample_sync_s"]+=perf_counter()-mark
        for j,e in expand.items():
            if j in inter and len(e)==3:committed_edges[j]+=1
            rows[j].extend(e)
            units[j].append(inp[j].tolist())
            sampled[j]+=1
            if states[j].phase=="ended":
                assert rows[j][-1]==EOS and len(rows[j])<=WINDOW
                done[j]="EOS_FINISHED"
            elif len(rows[j])>=WINDOW:
                done[j]="TOKEN_LIMIT"
        if expand and "time_to_first_raw_s" not in totals:
            totals["time_to_first_raw_s"]=perf_counter()-t0
        if not all(done):
            if compact:
                keep=[k for k,r in enumerate(live_ids) if not done[r]]
                if len(keep)<len(live_ids):
                    order=torch.as_tensor(keep,device=device,dtype=torch.long)
                    cache=[tuple(x.index_select(0,order) for x in block) for block in cache]
                    live_ids=[live_ids[k] for k in keep]
            x=torch.as_tensor(inp[live_ids],device=device).unsqueeze(1)
            h,cache=pass_model(x,cond[live_ids],cache,pos,"suffix")
            totals["suffix_steps"]+=1
            totals["suffix_dense_rows"]+=len(live_ids)
            pos+=1
    if phase_events:phase_events[2].record()
    sync()
    if phase_events:
        totals["prefill_gpu_timeline_s"]=phase_events[0].elapsed_time(phase_events[1])/1000.
        totals["suffix_gpu_timeline_s"]=phase_events[1].elapsed_time(phase_events[2])/1000.
    totals["suffix_host_s"]=perf_counter()-before
    elapsed=perf_counter()-t0
    if stamp:
        for name,x,y in marks:totals[name+"_cuda_event_s"]+=x.elapsed_time(y)/1000.
    totals.update(wall_s=elapsed,batch=all_size,complete=sum(s=="EOS_FINISHED" for s in done),
                  raw_postprompt=sum(len(r)-len(raw_prompt) for r in rows),
                  event_edges_started=sum(started_edges),event_edges_accepted=sum(committed_edges),
                  used_backbone_units=sum(sampled),
                  prefill_dense_rows=totals["prefill_steps"]*all_size)
    out=[]
    for spec,seq,term,nw,encoded,ns,nc in zip(q,rows,done,sampled,units,started_edges,committed_edges,strict=True):
        term=term or "TOKEN_LIMIT"
        passed=term=="EOS_FINISHED"
        if passed:
            assert advance(Prefix(C2),masks,seq,WINDOW).phase=="ended"
        out.append(spec|dict(record_id=spec["method"]+":"+spec["request_id"],policy=spec["method"],
                    checkpoint_sha256=info["sha256"],terminal=term,readout_status="OK" if passed else term,
                    token_ids=seq,slices=" ".join(TOKENS[i] for i in seq[:-1]) if passed else "",
                    logical_tokens=len(seq),first_eos=len(seq)-1 if passed else None,encoded_suffix_units=encoded,
                    codec_backbone_units=nw,event_edges_started=ns,event_edges_accepted=nc,completion_s=elapsed,engine=device,validation="exact_frozen_C2"))
    return out,dict(totals)


def native159(panel,info,guard,device,scope,draws=8):
    from condition141 import setup
    from b2_prompt import ScopedScheduler
    m,g,c,ck=setup(device,"CURRENT_C2",INIT)
    assert ck==info["sha256"]
    req=list(specs(panel,draws,"B0",scope))
    out=[]
    timing=[]
    for k,t in enumerate(panel):
        guard.check()
        q=req[k*draws:(k+1)*draws]
        s=ScopedScheduler(m,g,c,device)
        for x in q:s.submit_request(x)
        if device=="cuda":torch.cuda.synchronize()
        t0=perf_counter()
        while s.waiting or s.active:
            if s.iteration%48==0:guard.check()
            s.schedule_iteration()
        if device=="cuda":torch.cuda.synchronize()
        sec=perf_counter()-t0
        log=s.collect_metrics()
        for r in log["records"]:
            r.update(policy="B0",record_id="B0:"+r["request_id"],engine=device,checkpoint_sha256=ck)
            if r["terminal"]!="EOS_FINISHED" or r["readout_status"]!="OK":r["slices"]=""
            out.append(r)
        timing.append(dict(arm="B0",target=t["target_id"],wall_s=sec,batch=draws,
                           prefill_steps=len(t["prompt"])+1,suffix_steps=len(log["iterations"]),
                           prefill_dense_rows=s.cache.prompt_row_tokens,
                           suffix_dense_rows=sum(z["physical_rows"] for z in log["iterations"]),
                           complete=sum(r["terminal"]=="EOS_FINISHED" for r in log["records"])))
        if (k+1)%16==0:print("native",k+1,sec,flush=True)
    return out,timing


def arm_resources(arm,info,device,cache=True):
    begin=perf_counter()
    m=make_model(info).eval()
    z=torch.load(info["path"],map_location="cpu",weights_only=True)
    assert z["arch"]==ARCH
    m.load_state_dict(z["model"],strict=True)
    m.to(device)
    if device=="cuda":torch.cuda.synchronize()
    setup_s=perf_counter()-begin
    if info["kind"]=="bpe":
        p=P153/"N07_hierarchical_periodic_tokenizer"
        bpe=Tokenizer.from_file(str(info.get("tokenizer",p/"bpe_tokenizer.json")))
        spans=read(info.get("expansions",p/"bpe_expansions.json"))
        a=BPEActions(spans,Masks(C2),cache)
    else:a=bpe=spans=None
    return m,a,bpe,spans,setup_s


def arm_decode(arm,panel,info,guard,device,scope,draws=8,diag=False,cache=True):
    if arm=="B0":return native159(panel,info,guard,device,scope,draws)
    m,a,b,sp,setup_s=arm_resources(arm,info,device,cache)
    q=list(specs(panel,draws,arm,scope))
    out=[]
    timing=[]
    if device=="cuda":torch.cuda.reset_peak_memory_stats()
    for k,t in enumerate(panel):
        guard.check()
        z,stats=decode_batch(m,info["kind"],q[k*draws:(k+1)*draws],info,device,guard,a,b,sp,diag)
        out.extend(z)
        timing.append(dict(arm=arm,target=t["target_id"],**stats))
        if (k+1)%16==0:print(arm,k+1,sum(x["wall_s"] for x in timing),flush=True)
    timing[0]["checkpoint_load_s"]=setup_s
    if device=="cuda":
        timing[0]["cuda_peak_Allocated_bytes"]=torch.cuda.max_memory_allocated()
        timing[0]["cuda_peak_Reserved_bytes"]=torch.cuda.max_memory_reserved()
    return out,timing


def configured_guard(path):
    import train141
    train141.ROOT=ROOT
    assert (MAN/"gate0_codec.json").exists() and (MAN/"target_validation_receipt.json").exists()
    g=train141.GpuGuard(path,allow_own=False)
    assert not g.lk["idle_resident_pids"]
    actual=str(torch.cuda.get_device_properties(0).uuid)
    assert actual in (g.uuid,g.uuid.removeprefix("GPU-"))
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32=False
    return g


def quality(arms,stage,device,guard,small=None):
    ids=read(MAN/"frozen_baselines.json")
    for arm in arms:assert arm in ids
    dest=DATA/stage
    dest.mkdir(parents=True,exist_ok=True)
    if small:
        panel=read(P153/"manifests/codec_panel.json")[:small]
    else:
        panel=read(MAN/"selected_targets.json")
        assert (MAN/"gate0_codec.json").is_file()
        assert (MAN/"target_validation_receipt.json").is_file()
    for arm in arms:
        if (dest/(arm+"_outputs.json")).exists():raise FileExistsError(arm)
        start=perf_counter()
        scope=stage if small else "P159|quality|independent"
        outs,time=arm_decode(arm,panel,ids[arm],guard,device,scope)
        raw_wall=perf_counter()-start
        assert len(outs)==len(panel)*8
        table(dest/(arm+"_timing.csv"),time)
        save(dest/(arm+"_outputs.json"),outs)
        save(dest/(arm+"_receipt.json"),dict(arm=arm,device=device,requests=len(outs),weight=ids[arm]["sha256"],
             wall_s=raw_wall,terminal=Counter(x["terminal"] for x in outs)))
