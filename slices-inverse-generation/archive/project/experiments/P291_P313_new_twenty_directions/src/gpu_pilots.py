"""Controlled H20 tests of frozen dense inference and new kernel contracts."""
from pathlib import Path
from collections import defaultdict
import csv,json,math
from time import perf_counter,perf_counter_ns
from random import Random
import numpy as np
import torch
from torch.nn import functional as F
from gpu_i07 import ROOT,load_function,times,ar,CP,conditions,sha
from model_pilots import traces,emit
from runtime_pilots import process_row,key64,philox
from lab268 import C2,WINDOW,TOKENS,Masks,new_state
from kv_cache_compaction import SlotKV

def check_topk(z,a,k):
    legal=z.masked_fill(~a,-torch.inf)
    vals,ids=legal.topk(k)
    true=z.shape[1]
    rank=torch.argsort(legal,dim=1,descending=True,stable=True)
    expected=rank[:,:k]
    if not torch.equal(ids,expected):
        equal=torch.gather(legal,1,expected)==vals
        assert bool(equal.all()),"torch TopK score contract"
    return vals,ids

def fused_reference(z,a,u,k,p,temp):
    masked=z.masked_fill(~a,-torch.inf)/temp
    vals,ix=torch.sort(masked,descending=True,stable=True)
    vals,ix=vals[:,:k],ix[:,:k]
    probs=vals.double().softmax(-1)
    cumulative=probs.cumsum(-1)-probs
    probs=probs.masked_fill(cumulative>p,0)
    probs=probs/probs.sum(-1,keepdim=True)
    cdf=probs.cumsum(-1)
    j=(cdf<u[:,None]).sum(-1).clamp_max(k-1)
    out=torch.zeros_like(z)
    out.scatter_(-1,ix,probs.float())
    return out,ix.gather(-1,j[:,None]).view(-1).int()

def sampling_gpu():
    f=ROOT/"build/new_kernels.cubin"
    fused=load_function(f,"fused_sampling")
    rng=load_function(f,"philox_words")
    plan_f=load_function(f,"plan_active")
    data=np.load(ROOT/"build/frozen_readouts.npz")
    meta=list(csv.DictReader((ROOT/"build/frozen_readouts.csv").open()))
    z0=data["logits"]; a0=data["legal"]
    rows=[]; top=[]; words=[]; plans=[]
    for cohort in ("dev","val","disc"):
        idx=[i for i,r in enumerate(meta) if r["cohort"]==cohort]
        for batch in (1,8,32):
            ids=idx[1::max(1,len(idx)//batch)][:batch]
            a=torch.tensor(a0[ids],device="cuda")
            cs=[(meta[i]["row_id"],int(meta[i]["position"])) for i in ids]
            keys=[key64(r) for r,_ in cs]
            keyarg=torch.tensor(np.asarray(keys,dtype=np.uint64).view(np.int64),device="cuda")
            steps=torch.tensor([s for _,s in cs],device="cuda",dtype=torch.int32)
            target=[philox(k,s) for k,(_,s) in zip(keys,cs,strict=True)]
            word=torch.empty(batch,dtype=torch.int32,device="cuda")
            rng(1,64,(keyarg,steps,word,batch))
            assert np.array_equal(word.cpu().numpy().view(np.uint32),target)
            if batch>1:
                perm=torch.arange(batch-1,-1,-1,device="cuda")
                outw=torch.empty_like(word)
                rng(1,64,(keyarg[perm],steps[perm],outw,batch))
                assert torch.equal(outw,word[perm])
            words.append(dict(cohort=cohort,batch=batch,exact_words=batch,exact_reordered=True,device=torch.cuda.get_device_name()))
            u=(torch.as_tensor(target,dtype=torch.float64,device="cuda")+.5)/2**32
            for dtype in (torch.float32,torch.bfloat16,torch.float16):
                payload=torch.tensor(z0[ids],device="cuda").to(dtype)
                z=payload.float().contiguous()
                for k,p,temp in ((183,1.,1.),(8,.9,.8)):
                    probs=torch.zeros_like(z)
                    tokens=torch.empty(batch,device="cuda",dtype=torch.int32)
                    def candidate():
                        # Driver ABI encodes float32 scalar arguments with their float bit pattern.
                        kargs=(z,a,u,probs,tokens,batch,k,int(np.float32(p).view(np.int32)),int(np.float32(temp).view(np.int32)))
                        fused(batch,256,kargs)
                        return probs,tokens
                    baseline=lambda:fused_reference(z,a,u,k,p,temp)
                    ref,expected=baseline()
                    got,tok=candidate()
                    err=float((got-ref).abs().max())
                    mismatch=int((tok!=expected).sum())
                    if err>2e-6 or mismatch:
                        raise ValueError((cohort,batch,str(dtype),k,p,err,mismatch))
                    in_dtype=str(dtype).split(".")[-1]
                    for rep,name,t_gpu,t_host in times(dict(dense_steps=baseline,fused=candidate),repeats=7,iters=30):
                        rows.append(dict(cohort=cohort,batch=batch,input_dtype=in_dtype,k=k,p=p,method=name,repeat=rep,
                                         gpu_us=t_gpu,host_us=t_host,max_abs=err,mismatch=mismatch,
                                         kernel_dtype="float32; conversion outside timing"))
                k=8
                zlegal=z.masked_fill(~a,-torch.inf)
                baseline=lambda:zlegal.topk(k)
                sort=lambda:torch.sort(zlegal,descending=True,stable=True)
                check_topk(z,a,k)
                for rep,name,t_gpu,t_host in times(dict(torch_topk=baseline,sort=sort),repeats=7,iters=35):
                    top.append(dict(cohort=cohort,batch=batch,dtype=in_dtype,method=name,repeat=rep,gpu_us=t_gpu,host_us=t_host,
                                    scope="public GPU baselines only; proposed bound measured on CPU"))
            cap=max(8,batch)
            inputs=torch.arange(cap,dtype=torch.int32,device="cuda")
            plan=torch.tensor([batch,7],dtype=torch.int32,device="cuda")
            out=torch.zeros_like(inputs)
            graph=torch.cuda.CUDAGraph()
            call=lambda:plan_f(1,64,(plan,inputs,out,cap))
            call()
            torch.cuda.synchronize()
            with torch.cuda.graph(graph):
                call()
            for size in sorted({0,1,batch,cap,cap+1}):
                staged=torch.tensor([size,7],dtype=torch.int32,device="cuda")
                update=lambda:plan.copy_(staged)
                def replay():
                    update()
                    graph.replay()
                def eager():
                    update()
                    call()
                out.fill_(-1)
                replay()
                ref=torch.full_like(inputs,-1)
                if size<=cap:ref[:size]=inputs[:size]+7
                assert torch.equal(ref,out)
                for rep,arm,t_gpu,t_host in times(dict(eager=eager,graph=replay),repeats=7,iters=60):
                    plans.append(dict(cohort=cohort,capacity=cap,rows=size,arm=arm,repeat=rep,gpu_us=t_gpu,host_us=t_host,exact=True))
    for j,results in ((6,rows),(7,top),(8,words),(9,plans)):emit(j,results,"gpu.csv")

@torch.inference_mode()
def profile_gpu():
    model=ar.load(CP,"cuda")
    props,_=conditions()
    b=[]
    o=[]
    timers=[]
    qrows=[]
    for cohort in ("dev","val","disc"):
        rows=traces(cohort)
        for batch in (1,8,32):
            panel=rows[::max(1,len(rows)//batch)][:batch]
            # Use matched positions to measure decode-only cached paths and ensure equivalence.
            max_len=min(64,min(len(r["tokens"]) for r in panel))
            ids=[r["tokens"][:max_len] for r in panel]
            x=torch.tensor([[ar.BOS,*seq] for seq in ids],device="cuda")
            y=torch.tensor((np.array([r["condition"] for r in panel])-props["loc"])/props["scale"],dtype=torch.float32,device="cuda")
            sym=y.new_zeros((batch,7))
            cache=SlotKV(model,batch)
            slots=list(range(batch))
            cache.prefill(slots,y,sym)
            for t in range(max_len+1):
                target=cache.decode(slots,[t]*batch,x[:,t:t+1])
            orig=model(x,prop=y,sym=sym)[0][:,-1]
            diff=float((target[:,0]-orig).abs().max())
            assert diff<7e-5,(batch,diff)
            states=[]
            masks=Masks(C2)
            for r in ids:
                st=new_state()
                for t in r:st.append(TOKENS[t])
                states.append(st)
            start=perf_counter_ns()
            for _ in range(100):
                aa=[masks.allowed_ids(s,WINDOW-max_len) for s in states]
            cpu_us=(perf_counter_ns()-start)/100/1000
            mask=torch.zeros_like(orig,dtype=torch.bool)
            for j,aa_i in enumerate(aa):mask[j,list(aa_i)]=True
            if not bool(mask.any(-1).all()):continue
            def f():return cache.decode(slots,[max_len]*batch,x[:,-1:])
            h=[]
            probe=model.head.register_forward_pre_hook(lambda _,a:h.append(a[0]))
            f()
            probe.remove()
            head_input=h[0]
            def backbone():
                original=model.head
                model.head=torch.nn.Identity()
                try:return f()
                finally:model.head=original
            # Avoid module reassignment costs: run native then repeat its frozen hidden and head separately.
            sample=lambda:orig.masked_fill(~mask,-torch.inf).softmax(-1).argmax(-1)
            for rep,mode,a,c in times(dict(kv_decode_total=f,dense_head=lambda:model.head(head_input),mask_softmax_argmax=sample),repeats=9,iters=80):
                timers.append(dict(cohort=cohort,batch=batch,position=max_len,repeat=rep,mode=mode,gpu_us=a,host_us=c,
                                   cpu_C2_us_batch=cpu_us,kv_slab_bytes=cache.highest_bytes,max_error=diff,stage="single cached decode"))
            # Genuine model attention rows with varying past positions, zero padding in reference.
            out_profiles=[]
            for i,r in enumerate(panel):
                n=min(len(r["tokens"]),16+i*3)
                u=torch.tensor([[ar.BOS,*r["tokens"][:n]]],device="cuda")
                fun=F.scaled_dot_product_attention
                collected=[]
                def record(q,k,v,*a,**kw):
                    collected.append((q[:,:,-1:].clone(),k.clone(),v.clone()))
                    return fun(q,k,v,*a,**kw)
                F.scaled_dot_product_attention=record
                try:model(u,prop=y[i:i+1],sym=sym[i:i+1])
                finally:F.scaled_dot_product_attention=fun
                out_profiles.append(collected[0])
            q=torch.cat([r[0] for r in out_profiles])
            lengths=[r[1].shape[-2] for r in out_profiles]
            maximum=max(lengths)
            kp=torch.cat([F.pad(r[1],(0,0,0,maximum-r[1].shape[-2])) for r in out_profiles])
            vp=torch.cat([F.pad(r[2],(0,0,0,maximum-r[2].shape[-2])) for r in out_profiles])
            active=(torch.arange(maximum,device="cuda")[None,:]<torch.tensor(lengths,device="cuda")[:,None])[:,None,None,:]
            def padded():return F.scaled_dot_product_attention(q,kp,vp,attn_mask=active)
            def unpadded():return torch.cat([F.scaled_dot_product_attention(*r) for r in out_profiles])
            err=float((padded()-unpadded()).abs().max())
            assert err<1e-5
            for rep,mode,a,c in times(dict(padded=padded,packed_individual=unpadded),repeats=7,iters=35):
                qrows.append(dict(cohort=cohort,batch=batch,mode=mode,repeat=rep,gpu_us=a,host_us=c,
                                  max_abs=err,sum_kv=sum(lengths),padded_kv=maximum*batch))
    emit(10,qrows,"gpu.csv")
    with (ROOT/"P291_baseline_audit/P291_gpu_profile.csv").open("x",newline="") as stream:
        w=csv.DictWriter(stream,fieldnames=list(timers[0]));w.writeheader();w.writerows(timers)
    return len(timers)

def main():
    t=perf_counter()
    torch.cuda.set_device(0)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    print("device",torch.cuda.get_device_properties(0),flush=True)
    sampling_gpu()
    n=profile_gpu()
    (ROOT/"logs/new_gpu_receipt.json").write_text(json.dumps(dict(model_profile_rows=n,gpu=torch.cuda.get_device_name(),
        capability=torch.cuda.get_device_capability(),max_allocated=torch.cuda.max_memory_allocated(),
        checkpoint=sha(CP),process_seconds=perf_counter()-t,no_generation=True),indent=2)+"\n")
if __name__=="__main__":
    with torch.inference_mode():
        main()
