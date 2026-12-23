"""Validation-only controls for APCL state information."""
from collections import defaultdict
from time import perf_counter
import apcl as protocol
from attribution import masks, measure, substate
from common256 import *
from torch.nn import functional as F

CONTROL_CSV=C/"P258_State_Ablation_Prefix_Results.csv"
OUT=D/"apcl/state_ablation"

def rank(x):
    _,ids,nums=torch.unique(x,sorted=True,return_inverse=True,return_counts=True)
    return (nums.cumsum(0)-nums*.5)[ids]/len(x)

@torch.no_grad()
def cached_cases(stream,tok,ln,prop,meta,ref,phases):
    cases=[]
    sums=torch.zeros(len(phases),dtype=torch.float64)
    counts=torch.zeros_like(sums)
    for grp in stream:
        x,y,c=tensors(grp,tok,ln,prop)
        v=y!=-100
        allowed=masks(grp,meta,x.shape[1])[v]
        s=torch.tensor([phases[q[0]] for i in grp for q in meta[i]])
        z=model_logits(ref,x,c)[v]
        log_ref=z.log_softmax(-1)
        invalid=-(log_ref.masked_fill(~allowed,-torch.inf).logsumexp(-1)).expm1()
        assert (invalid>=-2e-6).all()
        counts+=torch.bincount(s,minlength=len(phases))
        sums+=torch.bincount(s,weights=invalid.double(),minlength=len(phases))
        cases.append((x,y,c,v,allowed,s,log_ref,invalid))
    assert (counts>0).all()
    return cases,sums/counts

def main():
    lock()
    start()
    OUT.mkdir()
    began=perf_counter()
    tok,ln=ar.token_data()
    lab,prop=conditions()
    official=load(P225/"P225_shared_audit/training_schedule.json")
    stream=official["updates"]
    val=official["val"]
    meta={i:substate(tok[i,:ln[i]].tolist()) for i in set(val)|{i for grp in stream for i in grp}}
    phases={s:i for i,s in enumerate(sorted({q[0] for grp in stream for i in grp for q in meta[i]}))}
    ref=ar.load(CP,"cpu").eval()
    cases,m0=cached_cases(stream,tok,ln,prop,meta,ref,phases)
    held={"REF":ref}
    for name in ("A3","A5","A7"):
        held[name]=protocol.lm_from_direct(D/"apcl/training",name)
    receipt={}
    for name in ("AS","AP","AC"):
        torch.manual_seed(protocol.SEED)
        p=ar.load(CP,"cpu").train()
        opt=torch.optim.AdamW(p.parameters(),lr=2e-4)
        curve=[]
        for j,(x,y,c,v,allowed,s,zr,invalid) in enumerate(cases,1):
            assert allowed.gather(1,y[v][:,None]).all()
            size=-allowed.sum(-1).float().log()
            phase=m0[s]
            if name=="AS":
                scores=rank(size)
            elif name=="AP":
                scores=rank(phase)
            else:
                scores=rank((rank(size)+rank(phase)+rank(invalid))/3.)
            lam=.75-.50*scores
            assert abs(float(lam.mean())-.5)<2e-6
            z=model_logits(p,x,c)[v]
            l=-z.log_softmax(-1).gather(1,y[v][:,None]).squeeze(1)
            lc=-z.masked_fill(~allowed,-1e8).log_softmax(-1).gather(1,y[v][:,None]).squeeze(1)
            kl=(zr.exp()*(zr-z.log_softmax(-1))).sum(1)
            loss=(l*(1-lam)+lc*lam+protocol.BETA*kl).mean()
            opt.zero_grad(set_to_none=True)
            loss.backward()
            assert torch.isfinite(torch.nn.utils.clip_grad_norm_(p.parameters(),1.))
            opt.step()
            curve.append(dict(update=j,tokens=int(v.sum()),loss=float(loss.detach()),
                 full_nll=float(l.mean().detach()),c2_nll=float(lc.mean().detach()),
                 kl=float(kl.mean().detach()),lambda_mean=float(lam.mean())))
        assert sum(x["tokens"] for x in curve)==136362
        weight=OUT/f"{name}.pt"
        torch.save(campaign.Predictor(name,p).state_dict(),weight)
        write_csv(OUT/f"{name}_learning.csv",curve)
        receipt[name]=dict(steps=len(curve),tokens=136362,checkpoint_sha=sha(weight))
        held[name]=p.eval()
    records=measure(held,val,meta,tok,ln,prop,lab,None,brief=True)
    report=[]
    for name in held:
        src=[r for r in records if r["arm"]==name]
        nt=sum(r["tokens"] for r in src)
        report.append(dict(arm=name,tokens=nt,**{
         k:sum(r[k]*r["tokens"] for r in src)/nt for k in src[0] if k not in ("arm","tokens")}))
    write_csv(CONTROL_CSV,report)
    dump(OUT/"receipt.json",dict(arms=receipt,phase_mass={s:float(m0[i]) for s,i in phases.items()},
          cuda_initialized=torch.cuda.is_initialized(),validation_structures=len(val),seconds=perf_counter()-began))

if __name__=="__main__":
    main()
