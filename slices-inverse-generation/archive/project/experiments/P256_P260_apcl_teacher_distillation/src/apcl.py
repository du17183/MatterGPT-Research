"""Conditional mass regularization with an equal-exposure native Transformer pilot."""
from collections import defaultdict
from time import perf_counter
from pathlib import Path
import math
import numpy as np
import torch
from torch.nn import functional as F
from common256 import *
from attribution import masks, substate, measure

SPECS={
    "A0":(0.,"none"),"A1":(1.,"none"),"A2":(.5,"none"),"A3":(.5,"full"),
    "A4":(.5,"legal"),"A5":("adaptive","full"),"A6":("adaptive","none"),
    "A7":("random","full"),"A25":(.25,"none"),"A75":(.75,"none"),"A0F":(0.,"none"),
}
ARMS=("B1","A0","A1","A2","A3","A4","A5","A6","A7","A0F")
BETA=.10
SEED=25601

def estimate_forward(batch,t):
    width=ar.CONFIG["n_embd"]
    q=t+1
    return int(2*batch*(26*q*width*width+4*q*q*width+q*width*len(TOKENS)))

def lambda_values(m,version,rng):
    if isinstance(version,float):
        return m.new_full(m.shape,version)
    uniq,inv,counts=torch.unique(m.detach(),sorted=True,return_inverse=True,return_counts=True)
    rank=(counts.cumsum(0)-counts*.5)[inv]/len(m)
    weight=.75-.50*rank
    if version=="random":
        weight=weight[torch.randperm(len(weight),generator=rng)]
    if abs(float(weight.mean())-.5)>2e-6:
        raise RuntimeError("Adaptive arm did not preserve mean lambda")
    return weight

def loss_values(z,truth,mask,ref,arm,rng):
    valid=truth!=-100
    z=z[valid]; true=truth[valid]; mask=mask[valid]
    if not mask.gather(-1,true[:,None]).all():
        raise ValueError("A supervised target not in frozen C2 support")
    gf=z.log_softmax(-1)
    cl=z.masked_fill(~mask,-1e8).log_softmax(-1)
    k=torch.arange(len(true))
    full=-gf[k,true]
    legal=-cl[k,true]
    mass=gf.masked_fill(~mask,-torch.inf).logsumexp(-1).exp()
    if ref is not None:
        fd=ref[valid].log_softmax(-1)
        cd=ref[valid].masked_fill(~mask,-1e8).log_softmax(-1)
        m=1.-fd.masked_fill(~mask,-torch.inf).logsumexp(-1).exp()
    else:
        if not isinstance(SPECS[arm][0],float) or SPECS[arm][1]!="none":
            raise ValueError("Arm needs frozen reference")
        m=torch.zeros_like(full)
    lam=lambda_values(m,SPECS[arm][0],rng)
    mode=SPECS[arm][1]
    if mode=="full":
        diff=(fd.exp()*(fd-gf)).sum(-1)
    elif mode=="legal":
        diff=(cd.exp()*(cd-cl)).sum(-1)
    else:
        diff=torch.zeros_like(full)
    loss=((1-lam)*full+lam*legal+BETA*diff).mean()
    finite=torch.isfinite(loss)
    if not finite:
        raise RuntimeError("Nonfinite APCL loss")
    return loss,dict(full_nll=float(full.mean().detach()),legal_nll=float(legal.mean().detach()),
         kl=float(diff.mean().detach()),lambda_mean=float(lam.mean()),lambda_min=float(lam.min()),lambda_max=float(lam.max()),
         legal_target_probability=float((-legal).exp().mean().detach()),invalid_mass=float((1.-mass).mean().detach()))

def math_test():
    rng=torch.Generator().manual_seed(SEED)
    z=torch.tensor([[[1.1,.1,.2,-.2],[3.,-.1,.4,1.8],[1.,2.,0.,3.]]],dtype=torch.float64,requires_grad=True)
    y=torch.tensor([[0,2,-100]])
    m=torch.tensor([[[True,True,False,False],[True,False,True,False],[False,False,True,False]]])
    f0,v0=loss_values(z,y,m,None,"A0",rng)
    f1,v1=loss_values(z,y,m,None,"A1",rng)
    assert torch.allclose(f0,F.cross_entropy(z.transpose(1,2),y))
    assert torch.allclose(f1,F.cross_entropy(z.masked_fill(~m,-torch.inf).transpose(1,2),y))
    for arm in SPECS:
        l,r=loss_values(z,y,m,z.detach().clone(),arm,rng)
        g,=torch.autograd.grad(l,z,retain_graph=True)
        assert torch.isfinite(g).all() and not g[0,-1].any()
        assert abs(r["kl"])<1e-12
    z2=z.detach().clone()
    z2[0,0,2:]+=3.
    gl,d2=loss_values(z2,y,m,z.detach(),"A4",rng)
    gf,d1=loss_values(z2,y,m,z.detach(),"A3",rng)
    assert abs(d2["kl"])<1e-12 and d1["kl"]>0
    fail=False
    try:
        loss_values(z,torch.tensor([[2,2,-100]]),m,z.detach(),"A5",rng)
    except ValueError:
        fail=True
    assert fail
    d=1e-5
    za=z.detach().clone(); zb=za.clone(); za[0,0,0]+=d;zb[0,0,0]-=d
    xp=lambda zz:loss_values(zz,y,m,z.detach(),"A3",rng)[0]
    aa,=torch.autograd.grad(xp(z),z)
    fd=(xp(za)-xp(zb))/(2*d)
    assert abs(float(fd-aa[0,0,0]))<1e-8
    return dict(full_kl_changed_invalid=d1["kl"],legal_kl_changed_invalid=d2["kl"],
        finite_difference_error=abs(float(fd-aa[0,0,0])),illegal_reference_rejected=True,
        masked_padding_zero_grad=True,objectives=tuple(SPECS))

def pack(indices,tok,ln,prop,meta):
    x,y,c=tensors(indices,tok,ln,prop)
    return x,y,c,masks(indices,meta,x.shape[1])

@torch.no_grad()
def ref_logits(base,p):
    return model_logits(base,p[0],p[2]).detach()

def step_model(net,arm,packed,target,opt,rng):
    x,y,p,m=packed
    z=model_logits(net,x,p)
    loss,r=loss_values(z,y,m,target,arm,rng)
    opt.zero_grad(set_to_none=True)
    loss.backward()
    norm=torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
    assert torch.isfinite(norm)
    opt.step()
    return r|dict(loss=float(loss.detach()),grad_norm=float(norm),supervised_tokens=int((y!=-100).sum()),
        estimate_forward_FLOPs=estimate_forward(len(p),x.shape[1]))

def needs(arm):
    return SPECS[arm][1]!="none" or isinstance(SPECS[arm][0],str)

def chosen_exposures(tok,ln,lab,old):
    stream=campaign.plan(ln,lab["Train"],seed=load(old)["seed"],steps=192)
    assert stream[:128]==load(old)["updates"]
    budget=sum(4*estimate_forward(len(b),int(ln[b].max())) for b in stream[:128])
    compute=np.cumsum([3*estimate_forward(len(b),int(ln[b].max())) for b in stream])
    idx=int(np.argmin(abs(compute-budget)))+1
    return stream[:max(128,idx)],idx,float(compute[idx-1]/budget)

def fit_smoke(tok,ln,prop,meta,ref,indices):
    out=[]
    for n in (32,128):
        rng=np.random.default_rng(SEED+n)
        torch.manual_seed(SEED+n)
        tr0=indices[:n]
        s=[rng.choice(tr0,8,replace=True).tolist() for _ in range(64 if n==32 else 96)]
        net=ar.load(CP,"cpu")
        opt=torch.optim.AdamW(net.parameters(),lr=3e-4)
        g=torch.Generator().manual_seed(SEED)
        probes=[pack(tr0[i:i+8],tok,ln,prop,meta) for i in range(0,len(tr0),8)]
        @torch.inference_mode()
        def metric():
            return float(np.mean([loss_values(model_logits(net,p[0],p[2]),p[1],p[3],None,"A0",g)[1]["full_nll"] for p in probes]))
        a=metric()
        stats=[]
        net.train()
        for j,ii in enumerate(s,1):
            pp=pack(ii,tok,ln,prop,meta)
            stats.append(dict(step=j,**step_model(net,"A5",pp,ref_logits(ref,pp),opt,g)))
        net.eval()
        b=metric()
        write_csv(B/f"smoke_{n}_learning.csv",stats)
        out.append(dict(n=n,updates=len(s),initial_NLL=a,final_NLL=b,pass_smoke=b<a*.99))
    dump(B/"apcl_smoke_receipt.json",out)
    assert all(x["pass_smoke"] for x in out)
    return out

def train():
    lock()
    assert (A/"attribution_receipt.json").is_file()
    start()
    t0=perf_counter()
    proof=math_test()
    dump(B/"kl_correctness.json",proof)
    write_csv(B/"P257_KL_Correctness.csv",[dict(test=k,result=v,pass_test=True) for k,v in proof.items()])
    specs=[dict(arm=k,lambda_policy=v[0],kl_direction="ref||student" if v[1]!="none" else "none",
           kl_support=v[1],temperature=1,beta=BETA if v[1]!="none" else 0.) for k,v in SPECS.items()]
    write_csv(B/"P257_Loss_Ablation.csv",specs)
    old=P225/"P225_shared_audit/training_schedule.json"
    val=load(old)["val"]
    tok,ln=ar.token_data()
    lab,prop=conditions()
    stream,idx,ratio=chosen_exposures(tok,ln,lab,old)
    all_train=sorted({i for ii in stream for i in ii},key=lambda i:key("P257 smoke example",i))
    roles=sorted(set(val)|set(all_train))
    meta={i:substate(tok[i,:ln[i]].tolist()) for i in roles}
    write_csv(B/"P257_C2_State_Correctness.csv",[dict(index=i,tokens=len(meta[i]),eos_token=TOKENS[tok[i,ln[i]-1]],
        illegal_tokens=0,tail_legal_count=len(meta[i][-1][4])) for i in roles])
    ref=ar.load(CP,"cpu")
    smoke=fit_smoke(tok,ln,prop,meta,ref,all_train)
    AP.mkdir()
    dest=AP/"training"
    dest.mkdir()
    pre=perf_counter()
    cache=[]
    bytes0=0
    for group in stream[:128]:
        inp=pack(group,tok,ln,prop,meta)
        x=ref_logits(ref,inp)
        cache.append(x)
        bytes0+=x.numel()*x.element_size()
    ref_time=perf_counter()-pre
    torch.manual_seed(SEED)
    result={}
    for arm in SPECS:
        begin=perf_counter()
        torch.manual_seed(SEED)
        model=ar.load(CP,"cpu").train()
        opt=torch.optim.AdamW(model.parameters(),lr=2e-4)
        g=torch.Generator().manual_seed(SEED)
        details=[]
        budget=idx if arm=="A0F" else 128
        for j,idxs in enumerate(stream[:budget],1):
            pp=pack(idxs,tok,ln,prop,meta)
            target=cache[j-1] if needs(arm) else None
            details.append(dict(step=j,**step_model(model,arm,pp,target,opt,g)))
            if j in (32,64,budget):
                out=dest/f"{arm}.pt" if j==budget else dest/f"{arm}_step{j}.pt"
                torch.save(campaign.Predictor(arm,model).state_dict(),out)
        write_csv(dest/f"{arm}_learning.csv",details)
        t=sum(x["estimate_forward_FLOPs"] for x in details)
        result[arm]=dict(steps=budget,tokens=sum(x["supervised_tokens"] for x in details),
          params=sum(v.numel() for v in model.parameters()),seconds=perf_counter()-begin,model_train_flops=3*t,
          ref_forward_FLOPs=t if needs(arm) else 0,ref_calls=budget if needs(arm) else 0,
          checkpoint_sha=sha(dest/f"{arm}.pt"),last_stats=details[-1])
        print(arm,result[arm],flush=True)
    models={"REF":ref}|{k:lm_from_direct(dest,k) for k in SPECS}
    validation=measure(models,val,meta,tok,ln,prop,lab,None,brief=True)
    nmodels={}
    for arm in models:
        r=[v for v in validation if v["arm"]==arm]
        nt=sum(v["tokens"] for v in r)
        nmodels[arm]=dict(arm=arm,tokens=nt,**{k:sum(v[k]*v["tokens"] for v in r)/nt
                       for k in r[0] if k not in ("tokens","arm")})
    write_csv(C/"P258_Property_Response.csv",list(nmodels.values()))
    assert len({r["tokens"] for k,r in result.items() if k!="A0F"})==1
    dump(dest/"receipt.json",dict(arms=result,validation=nmodels,device="CPU",seed=SEED,
        cache=dict(teacher_calls=128,bytes=bytes0,dtype="float32",seconds=ref_time,reused_across_arms=True),
        a0f_matched_ratio=ratio,cpu_seconds=perf_counter()-t0,reference_sha=sha(CP)))
    dump(C/"P258_Training_Schedule.json",dict(step_indices=stream,equal_FLOP_steps=idx,total_match_ratio=ratio))
    dump(B/"apcl_train_gate.json",dict(go=True,smokes=smoke,law=proof,supervised_structures=len(meta)))

def lm_from_direct(dest,arm):
    m=campaign.Predictor(arm,ar.load(CP,"cpu"))
    m.load_state_dict(torch.load(dest/f"{arm}.pt",map_location="cpu",weights_only=True),strict=True)
    return m.base.eval()

def generate():
    lock()
    start()
    targets=panel("P258 APCL fresh")
    dump(C/"P258_Generation_Targets.json",targets)
    campaign.DATA=AP;campaign.ARMS=ARMS
    for a in ARMS:
        campaign.generate(a,targets)
    campaign.combine()

if __name__=="__main__":
    import sys
    {"train":train,"generate":generate}[sys.argv[1]]()
