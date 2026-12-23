"""Restore frozen I13 predictions and measure conditional probabilities."""
from collections import defaultdict
from time import perf_counter
import numpy as np
import torch
from torch.nn import functional as F
from common256 import *

def semantic(t):
    if t==ar.EOS:
        return "EOS"
    w=TOKENS[t]
    if w in C2.elements:
        return "node"
    if w in C2.indices:
        return "endpoint"
    if w in C2.labels:
        return "translation"
    raise RuntimeError(f"Unknown token phase {w}")

def substate(seq):
    m=Masks(C2)
    p=Prefix(C2)
    out=[]
    for pos,t in enumerate(seq):
        left=WINDOW-pos
        allowed=m.allowed_ids(p,left)
        if t not in allowed:
            raise ValueError(f"Inadmissible reference token {pos}, {TOKENS[t]}, {p.phase}")
        out.append((p.phase,p.n,p.n-p.coverage_bits.bit_count(),left,allowed,semantic(t)))
        if t!=ar.EOS:
            p.append(TOKENS[t])
    return out

def masks(ii,meta,width):
    y=torch.zeros((len(ii),width,len(TOKENS)),dtype=torch.bool)
    for i,t in enumerate(ii):
        for j,q in enumerate(meta[t]):
            y[i,j,list(q[4])]=True
        y[i,len(meta[t]):,ar.EOS]=True
    return y

def paired_perturb(p,lab,ii):
    delta=torch.tensor([.25,.35],dtype=p.dtype)/torch.tensor(lab["scale"],dtype=p.dtype)
    a=p.clone(); a[:,0]+=delta[0]
    b=p.clone(); b[:,1]+=delta[1]
    both=p+delta
    mapped=ii[1:]+ii[:1]
    perm=torch.tensor(((lab["y"][mapped]-lab["loc"])/lab["scale"]),dtype=p.dtype)
    avg=torch.zeros_like(p)
    absent=[]
    it=lab["Train"]
    for index in ii:
        z=int(key("P258 no current target condition",index)[:12],16)
        absent.append((lab["y"][it[z%len(it)]]-lab["loc"])/lab["scale"])
    unrelated=torch.tensor(np.asarray(absent),dtype=p.dtype)
    return dict(correct=p,energy_only=a,gap_only=b,both=both,
               shuffled=perm,mean=avg,unrelated_target_marginal=unrelated)

def kl(left,right):
    return (left.exp()*(left-right)).sum(-1)

def js(left,right):
    m=torch.logaddexp(left,right)-np.log(2.)
    return (kl(left,m)+kl(right,m))*.5

@torch.inference_mode()
def measure(model_dict,ids,meta,tok,ln,prop,lab,structures,brief=False):
    result=[]
    for k in range(0,len(ids),8):
        ii=ids[k:k+8]
        x,y,p=tensors(ii,tok,ln,prop)
        valid=y!=-100
        weights=masks(ii,meta,x.shape[1])[valid]
        yu=y[valid]
        ind=list(zip(*torch.where(valid),strict=True))
        pert=paired_perturb(p,lab,ii)
        reference={}
        for arm,net in model_dict.items():
            z={name:model_logits(net,x,q)[valid].double() for name,q in pert.items()}
            ff={name:logit.log_softmax(-1) for name,logit in z.items()}
            # All illegal entries receive an identical finite sentinel for KL calculus,
            # so exponentiation gives exact zero there in float64.
            cc={name:logit.masked_fill(~weights,-1e8).log_softmax(-1) for name,logit in z.items()}
            raw=ff["correct"]
            constrained=cc["correct"]
            mass=(z["correct"].masked_fill(~weights,-torch.inf).logsumexp(-1)-z["correct"].logsumexp(-1)).exp()
            true=raw.gather(1,yu[:,None]).squeeze(1).exp()
            true_c=constrained.gather(1,yu[:,None]).squeeze(1).exp()
            err=(true-mass*true_c).abs()
            if float(err.max())>=1e-10:
                k=int(err.argmax()); print(arm,k,err[k].item(),true[k].item(),mass[k].item(),true_c[k].item(),yu[k].item(),weights[k,int(yu[k])].item(),z["correct"].dtype,flush=True); raise RuntimeError("probability identity")
            if arm=="REF":
                reference=(raw,constrained)
            record=dict(target_raw=true.numpy(),target_legal=true_c.numpy(),invalid_mass=(1-mass).numpy(),
               full_kl_ref=kl(reference[0],raw).numpy(),legal_kl_ref=kl(reference[1],constrained).numpy(),
               full_js_ref=js(reference[0],raw).numpy(),legal_js_ref=js(reference[1],constrained).numpy())
            for m in list(pert)[1:]:
                record["full_js_"+m]=js(raw,ff[m]).numpy()
                record["legal_js_"+m]=js(constrained,cc[m]).numpy()
            if brief:
                result.append(dict(arm=arm,tokens=len(raw),**{name:float(val.mean()) for name,val in record.items()}))
                continue
            for r,(i,pos) in enumerate(ind):
                i,pos=int(i),int(pos)
                idx=ii[i]
                row=structures[idx]
                phase,n,miss,left,allowed,token_type=meta[idx][pos]
                result.append(dict(arm=arm,material=row["id"],composition=row["composition"],
                   e=float(lab["y"][idx,0]),gap=float(lab["y"][idx,1]),elements=",".join(sorted(set(row["atoms"]))),
                   token_position=pos,token=TOKENS[int(yu[r])],phase=phase,token_type=token_type,
                   nodes=n,uncovered=miss,steps_remaining=left,allowed_count=len(allowed),
                   **{name:float(v[r]) for name,v in record.items()}))
    return result

def aggregate(rows0,by):
    buckets=defaultdict(list)
    metrics=[m for m in rows0[0] if m.startswith(("target_","invalid_","full_","legal_"))]
    for r in rows0:
        buckets[tuple(r[k] for k in by)].append(r)
    return [dict(zip(by,k))|dict(tokens=len(q),**{m:float(np.mean([x[m] for x in q])) for m in metrics})
         for k,q in sorted(buckets.items())]

def run():
    lock()
    start()
    t0=perf_counter()
    tok,ln=ar.token_data()
    lab,prop=conditions()
    old=P225/"P225_shared_audit/training_schedule.json"
    val=load(old)["val"]
    names=("B3","I13")
    models={"REF":ar.load(CP,"cpu")}|{arm:lm(P225/"data/training",arm) for arm in names}
    meta={i:substate(tok[i,:ln[i]].tolist()) for i in val}
    structures=list(read_rows())
    attr=measure(models,val,meta,tok,ln,prop,lab,structures)
    write_csv(A/"P256_Token_Level_Attribution.csv",attr)
    for r in attr:
        r["legal_bin"]="small" if r["allowed_count"]<=5 else "medium" if r["allowed_count"]<=20 else "large"
        r["target_region"]=("low_E" if r["e"]<-1.5 else "high_E")+"/"+("gap_gt_.2" if r["gap"]>.2 else "gap_le_.2")
    write_csv(A/"P256_Constraint_Mass_Analysis.csv",aggregate(attr,("arm","token_type","legal_bin")))
    write_csv(A/"P256_Reference_Distribution_Analysis.csv",aggregate(attr,("arm","token_type","target_region")))
    historical=csv_rows(P225/"data/discovery/per_target.csv")
    paired={arm:{v["target"]:v for v in historical if v["arm"]==arm} for arm in names}
    assert set(paired["B3"])==set(paired["I13"]) and len(paired["B3"])==12
    effects=[]
    mf=("eform_hit","gap_hit","reasonable","unique","joint")
    for t in sorted(paired["B3"]):
        b,i=paired["B3"][t],paired["I13"][t]
        effects.append(dict(target=t,e=b["target_e"],gap=b["target_gap"],n=b["n"],
                            **{k:float(i[k])-float(b[k]) for k in mf}))
    write_csv(A/"P256_I13_Target_Effects.csv",effects)
    for k,n in (("unique",.03125),("eform_hit",-10/96),("gap_hit",3/96)):
        assert abs(sum(r[k] for r in effects)/96-n)<1e-10
    whole=aggregate(attr,("arm",))
    end=perf_counter()-t0
    dump(A/"attribution_receipt.json",dict(cpu_seconds=end,contexts=len(val),per_model_tokens=len(attr)//len(models),
          models={arm:sha(P225/"data/training"/f"{arm}.pt") for arm in names}|{"REF":sha(CP)},
          schedule=sha(old),whole=whole,old_targets=len(effects),no_unknown_targets=True))
    print("attribution",len(attr),end,flush=True)
if __name__=="__main__":
    run()
