"""Frozen P45 mechanism probes. No optimizer and no CUDA."""
import csv
import hashlib
import json
import time
from pathlib import Path

import torch
from data45 import batch, get, STOI, EOS, HERE, START, START_SHA, sha
from mtp45 import Architecture, loss
from constraints import Grammar
from mask30 import Masks, Prefix

R=Path(__file__).resolve().parents[1]
GRAMMAR=Grammar(STOI)
WINDOW=415

def write(name,rows):
    with (R/"evidence"/name).open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def state(tokens):
    s=Prefix(GRAMMAR)
    for x in tokens:s.append(GRAMMAR.itos[x])
    return s

def masked(z, ids):
    out=torch.zeros(z.shape[-1],dtype=torch.float64)
    out[list(ids)]=z[list(ids)].double().softmax(-1)
    return out

def metric(a,b):
    denom=a.norm()*b.norm()
    if denom==0:return None
    return float(torch.dot(a.flatten(),b.flatten())/denom)

def checkpoint(m,arm,step):
    folder=HERE/"runs"/arm/f"step_{step}"
    path=folder/"model.pt"
    if step==0 and not (folder/"identities.json").is_file():
        assert sha(START)==START_SHA
        return START_SHA+"+aux_init_450423",sum(v.numel() for v in m.state_dict().values())
    truth=json.loads((folder/"identities.json").read_text())["model_sha"]
    if sha(path)!=truth:raise ValueError(path)
    d=torch.load(path,map_location="cpu",weights_only=True)
    data=d.get("model",d)
    m.load_state_dict(data,strict=True)
    return truth,sum(v.numel() for v in data.values())

def project(m, row):
    ids=row["ids"]
    mi=Masks(GRAMMAR)
    found=None
    for t in range(5,len(ids)-3):
        base=state(ids[1:t+1])
        support=mi.allowed_ids(base,WINDOW-t)
        if base.phase in ("edge","second") and len(support)>1 and EOS not in support:
            found=(t,support)
            break
    if found is None:return None
    t,support=found
    x,_,_,p,s,_=batch([row])
    x=x[:,:t+1]
    z,h,_=m(x,p,s,aux=True)
    p1=masked(z[0,-1],support)
    full=torch.zeros_like(p1)
    trunc=torch.zeros_like(p1)
    top=sorted(support,key=lambda i:(-float(p1[i]),i))[:4]
    te=[]
    for j in range(0,len(support),16):
        ii=list(support[j:j+16])
        xx=torch.cat([x.repeat(len(ii),1),torch.as_tensor(ii)[:,None]],dim=1)
        zz=m(xx,p.repeat(len(ii),1),s.repeat(len(ii),1))
        for k,token in enumerate(ii):
            branch=state(ids[1:t+1]+[token])
            nxt=mi.allowed_ids(branch,WINDOW-t-1)
            if not nxt:raise ValueError((row["group"],t,token))
            v=masked(zz[k,-1],nxt)*p1[token]
            full+=v
            if token in top:trunc+=v
            te.append((token,float(p1[token]),len(nxt)))
    capture=trunc.sum()
    direct=h[0][0,-1].double().softmax(-1)
    assert torch.isclose(full.sum(),torch.ones((),dtype=full.dtype),atol=1e-12,rtol=0.)
    assert torch.all(trunc<=full+1e-12)
    dist=.5*(full-trunc/capture).abs().sum()
    assert dist <= 1-capture+1e-10
    return dict(group=row["group"],site=t,phase=base.phase,branches=len(support),kept_mass=float(capture),
                exact_tv_top4=float(dist),envelope=float(1-capture),
                direct_h2_outside_two_step_support=float(direct[full==0].sum()),
                tv_direct_to_marginal=float(.5*(direct-full).abs().sum()),
                logical_rows=len(support)+1,physical_forwards=(len(support)+15)//16+1,
                full=full.tolist(),truncated=trunc.tolist(),direct_h2=direct.tolist(),branch_counts=te)

def main():
    torch.set_num_threads(2)
    train=get("A_train")
    train=sorted((q for q in train if 24<=len(q["ids"])<=112),key=lambda x:hashlib.sha256(x["group"].encode()).hexdigest())[:16]
    assert len(train)==16
    grads=[];checks=[];marg=[]
    for a in ("M3","M3K2","M4"):
        m=Architecture(a).eval()
        for step in (0,2000):
            started=time.perf_counter()
            identity,params=checkpoint(m,a,step)
            selected=(m.base.ln_f.weight,m.base.head.weight,m.base.blocks_1[-1].attn.proj.weight)
            for k in range(0,len(train),4):
                x,y,roles,p,s,swap=batch(train[k:k+4])
                _,parts=loss(m,x,y,p,s,swap)
                from data45 import aux_targets
                supervised=(int(y.ne(-100).sum()),)+tuple(int(v.ne(-100).sum()) for v in aux_targets(y,swap,ea=a=="M4")[:len(parts)-1])
                aa=[torch.autograd.grad(head,selected,retain_graph=j!=len(parts)-1) for j,head in enumerate(parts)]
                for i,left in enumerate(parts):
                    for j,right in enumerate(parts[i+1:],i+1):
                        gs,hs=aa[i],aa[j]
                        for name,u,v in zip(("ln_f","shared_readout","last_property_projection"),gs,hs,strict=True):
                            grads.append(dict(arm=a,step=step,batch=k//4,group_ids="|".join(r["group"] for r in train[k:k+4]),
                                              left=i+1,right=j+1,parameter=name,cosine=metric(u,v),
                                              norm_left=float(u.norm()),norm_right=float(v.norm()),
                                              CE_left=float(left.detach()),CE_right=float(right.detach()),
                                              labels_left=supervised[i],labels_right=supervised[j]))
            if a=="M3K2" and step==2000:
                with torch.inference_mode():
                    marg=[res for row in train if (res:=project(m,row)) is not None]
            checks.append(dict(arm=a,step=step,sha=identity,state_tensor_elements=params,cpu_wall_s=time.perf_counter()-started))
            print(checks[-1],flush=True)
    write("p45_gradient_probe.csv",grads)
    write("p45_checkpoint_checks.csv",checks)
    (R/"evidence/two_step_marginal.json").write_text(json.dumps(marg,indent=2))
    assert not torch.cuda.is_initialized()
if __name__=="__main__":main()
