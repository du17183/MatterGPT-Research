"""Constrained readout, precision, KV perturbation and greedy block pilots."""
from pathlib import Path
from contextlib import contextmanager
from collections import defaultdict
import csv,json,math
from time import perf_counter_ns

import numpy as np
import torch
from torch.nn import functional as F
from lab268 import ar,CP,conditions,C2,TOKENS,WINDOW, new_state, Masks

ROOT=Path(__file__).resolve().parents[1]

def emit(j,rows,name="pilot.csv"):
    out=ROOT/f"P{292+j}_J{j:02}"
    out.mkdir(exist_ok=True)
    with (out/name).open("x",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def traces(cohort):
    return [json.loads(line) for line in (ROOT/f"manifests/{cohort}_trace.jsonl").read_text().splitlines()]

def distribution(ref,z,valid):
    ids=np.flatnonzero(valid)
    a,b=ref[ids],z[ids]
    p=F.log_softmax(torch.as_tensor(a).double(),-1).exp().numpy()
    q=F.log_softmax(torch.as_tensor(b).double(),-1).exp().numpy()
    take=min(len(ids),5)
    return dict(top1=int(a.argmax()==b.argmax()),topk_overlap=len(set(np.argsort(-a,kind="stable")[:take])&
              set(np.argsort(-b,kind="stable")[:take]))/take,
              tv=float(np.abs(p-q).sum()/2),
              kl=float((p*(np.log(p)-np.log(q))).sum()),err=float(abs(a-b).max()))

def margin(x):
    if len(x)<2:return math.inf
    y=np.partition(x,len(x)-2)[-2:]
    return float(y.max()-y.min())

def readouts():
    d=np.load(ROOT/"build/frozen_readouts.npz")
    meta=list(csv.DictReader((ROOT/"build/frozen_readouts.csv").open()))
    x,w,orig,exit,legal=[d[k] for k in ("hidden","weight","logits","untrained_readout","legal")]
    r1=[]
    for row,z,a,m in zip(meta,orig,exit,legal,strict=True):
        r1.append(dict(**row,all_margin=margin(a),legal_margin=margin(a[m]),**distribution(z,a,m)))
    emit(1,r1)
    # Products evaluated in the original dtype after casting both operands.
    # The actual FP16/BF16/FP8/INT8 GEMM instruction cost is out of this diagnostic.
    precision={"fp16_operand":torch.float16,"bf16_operand":torch.bfloat16}
    if hasattr(torch,"float8_e4m3fn"):precision["fp8_e4m3_operand"]=torch.float8_e4m3fn
    x0,w0=torch.tensor(x),torch.tensor(w)
    def int8(x):
        scale=x.abs().amax(-1,keepdim=True).clamp_min(1e-10)/127
        return (x/scale).round().clamp(-127,127)*scale
    methods={name:(x0.to(dtype).float(),w0.to(dtype).float()) for name,dtype in precision.items()}
    methods["int8_operand_rowwise"]=(int8(x0),int8(w0))
    rows=[]
    for method,(u,v) in methods.items():
        start=perf_counter_ns()
        z=(u@v.T).numpy()
        ns=perf_counter_ns()-start
        ux=u.double(); vx=v.double()
        err_inputs=(x0.double()-ux).abs()@w0.double().abs().T + ux.abs()@(w0.double()-vx).abs().T
        dot_round=2*(96*2**-24)/(1-96*2**-24)
        bound=(err_inputs+dot_round*(x0.double().abs()@w0.double().abs().T+ux.abs()@vx.abs().T)).numpy()
        for i,m in enumerate(legal):
            a=z[i][m]; e=bound[i][m]; win=int(a.argmax())
            l=a[win]-e[win]
            remaining=np.delete(a+e,win)
            cert=bool(len(remaining)==0 or l>max(remaining))
            stat=distribution(orig[i],z[i],m)
            rows.append(dict(**meta[i],method=method,cert=cert,within_bound=float(np.max(abs(orig[i]-z[i])-bound[i]))<=0,
                offline_matmul_ns=ns,**stat))
    emit(2,rows)

@contextmanager
def attention(modify):
    original=F.scaled_dot_product_attention
    F.scaled_dot_product_attention=lambda q,k,v,*a,**p: original(q,*modify(k,v),*a,**p)
    try:
        yield
    finally:
        F.scaled_dot_product_attention=original

def quant(x,bits,axis):
    positive=2**(bits-1)-1
    scale=x.abs().amax(axis,keepdim=True).clamp_min(1e-12)/positive
    return (x/scale).round().clamp(-positive,positive)*scale

@torch.inference_mode()
def kv():
    model=ar.load(CP,"cpu")
    props,_=conditions()
    r3=[];r4=[];r5=[]
    for cohort in ("dev","val","disc"):
        by=defaultdict(list)
        for r in traces(cohort):
            by[r["target"]].append(r)
        for group,rr in sorted(by.items()):
            row=min(rr,key=lambda r:r["draw"])
            seq=row["tokens"]
            p=len(seq)//2
            prefix=seq[:p]
            y=torch.tensor((np.array([row["condition"]])-props["loc"])/props["scale"],dtype=torch.float32)
            sym=y.new_zeros((1,7))
            state=new_state()
            for i in prefix:state.append(TOKENS[i])
            mask=Masks(C2)
            legal=np.zeros(len(TOKENS),dtype=bool)
            legal[list(mask.allowed_ids(state,WINDOW-p))]=True
            if not legal.any():continue
            x=torch.tensor([[ar.BOS,*prefix]])
            def logits():
                return model(x,prop=y,sym=sym)[0][0,-1].numpy()
            ref=logits()
            identity=dict(cohort=cohort,target=group,row_id=row["row_id"],position=p,
                          legal=int(legal.sum()),phase=state.phase)
            def kivi_like(k,v):
                # Asymmetric axes, final 8 exact. Block granularity simplified for this pilot.
                return tuple(torch.cat([quant(a[:,:,:-8],2,ax),a[:,:,-8:]],-2)
                             if a.shape[-2]>8 else a for a,ax in ((k,-2),(v,-1)))
            def mixed(k,v):
                # Exact tail increases where decision is between >1 endpoint.
                tail=16 if state.phase in {"edge","second"} and legal.sum()>1 else 4
                return tuple(torch.cat([quant(a[:,:,:-tail],4,ax),a[:,:,-tail:]],-2)
                             if a.shape[-2]>tail else a for a,ax in ((k,-2),(v,-1)))
            for name,func in (
                ("fp16_kv",lambda k,v:(k.half().float(),v.half().float())),
                ("int8_pair",lambda k,v:(quant(k,8,-1),quant(v,8,-1))),
                ("asymmetric_2bit",kivi_like),
                ("phase_tail_4bit",mixed)):
                with attention(func):
                    t=perf_counter_ns(); z=logits(); ns=perf_counter_ns()-t
                r3.append(dict(**identity,method=name,elapsed_ns=ns,**distribution(ref,z,legal)))
            n=x.shape[1]+1
            budget=max(3,n//2)
            words=[None,None,*[TOKENS[i] for i in prefix[:-1]]]
            def retain(k,v,policy):
                assert k.shape[-2]==n
                tail=np.arange(n-1)
                if policy=="recent":keep=tail[-(budget-1):]
                else:
                    strength=k[0,:,:-1,:].square().sum(dim=(0,2)).numpy().copy()
                    if policy=="endpoint_norm":
                        boost=np.array([isinstance(word,str) and word.isdigit() for word in words])
                        strength += float(strength.mean()) * boost
                    keep=sorted(np.argsort(-strength,kind="stable")[:budget-1])
                ids=torch.tensor([*keep,n-1])
                # Earlier queries are only an instrument to obtain the last-layer final query.
                # Keep the original layout and mask keys via a one-query wrapper below.
                return k.index_select(-2,ids),v.index_select(-2,ids)
            original=F.scaled_dot_product_attention
            for name in ("recent","key_norm","endpoint_norm"):
                def last_only(q,k,v,*a,**kwargs):
                    full=original(q,k,v,*a,**kwargs)
                    cut=retain(k,v,name)
                    full[:,:,-1:]=original(q[:,:,-1:],*cut,is_causal=False,dropout_p=0.)
                    return full
                F.scaled_dot_product_attention=last_only
                try:z=logits()
                finally:F.scaled_dot_product_attention=original
                r4.append(dict(**identity,method=name,retained=budget,full=n,**distribution(ref,z,legal)))
            if cohort=="disc":
                r5.append(jacobi(model,y,sym,prefix,identity))
    emit(3,r3)
    emit(4,r4)
    emit(5,r5)

def jacobi(model,y,sym,prefix,identity):
    offset=len(prefix)
    def eval_full(tokens):
        return model(torch.tensor([[ar.BOS,*tokens]]),prop=y,sym=sym)[0][0].numpy()
    def pick(seq,z):
        state=new_state()
        for tok in seq:state.append(TOKENS[tok])
        allowed=Masks(C2).allowed_ids(state,WINDOW-len(seq))
        return max(allowed,key=lambda t:(float(z[t]),-t)) if allowed else ar.EOS
    target=[]
    for i in range(4):
        seq=[*prefix,*target]
        tok=pick(seq,eval_full(seq)[-1])
        target.append(tok)
        if tok==ar.EOS:break
    # Begin with real stale continuation from the requested fitting context; seed it once
    # with unmasked greedy and repeat, never read the held reference future.
    block=[int(eval_full(prefix)[-1].argmax())]*4
    before=block.copy()
    calls=1
    accept=0
    first=0
    while calls<5:
        # The future-slot logits are verified only while their proposed prefix is exact.
        z=eval_full([*prefix,*block[:-1]])
        calls+=1
        new=[]
        accept=0
        for i in range(len(target)):
            tok=pick([*prefix,*block[:i]],z[offset+i])
            new.append(tok)
            if i==accept and tok==block[i]:accept+=1
            if tok==ar.EOS:break
        if calls==2:first=accept
        if accept==len(target):
            assert block[:len(target)]==target
            break
        block=[*new,*before[len(new):]]
    return dict(**identity,target_tokens=len(target),greedy_target=str(target),first_verified=first,
                final_verified=accept,block_calls=calls,ordinary_calls=len(target),
                scope="teacher prefix, four FP32 greedy future slots; trained Jacobi not evaluated")

if __name__=="__main__":
    torch.set_num_threads(2)
    readouts()
    kv()
