"""Train explicit missing-condition semantics and measure actual AR-task gradients."""
from collections import Counter,defaultdict
from hashlib import sha256
from time import perf_counter

import numpy as np
import torch
from torch.nn import functional as F
import campaign
from common251 import *

SEEDS=(25301,25302,25303)
STAGES=(32,128)
TASKS=("E","B","EB")

def label_audit():
    p=E/"P26_dataset_reconstruction/reports/P26_dataset_A_manifest.csv"
    old=rows(p)
    c=Counter()
    recovery={}
    rec=[]
    for r in old:
        e,b=[float(r[x]) for x in ("Formation_Energy_eV_per_atom","Band_Gap_eV")]
        text=r["CIF"]
        h=sha256(text.encode()).hexdigest()
        strict=r["Eligible_Method_Strict"].lower()=="true"
        assert h==r["CIF_SHA256"] and np.isfinite(e) and np.isfinite(b)
        c[(r["Split"],r["Calculation_Method"],strict)]+=1
        recovery[r["Group_ID"]]=(r["Source_Material_IDs"],e,b)
        rec.append(dict(id=r["Group_ID"],cif_sha=h,split=r["Split"],formation_energy_ev_per_atom=e,
                       band_gap_ev=b,method=r["Calculation_Method"],strict_method=strict))
    assert len(rec)==2379
    write_csv(C/"P253_P26_A_label_identity.csv",rec)
    ref=E/"P141_P145_transformer_property_learning/data/A_P26_snapshot_identity_audit.csv"
    q=rows(ref)
    assert len(q)==2379
    assert len({r["id"] for r in q})==len(q)
    for r in q:
        e,b=recovery[r["id"]][1:]
        assert abs(float(r["eform"])-e)<1e-10 and abs(float(r["gap"])-b)<1e-10
    t=load(E/"P195_P199_property_conditioned_diffusion/data/data_receipt.json")
    l=np.load(LABELS)
    assert len(l["y"])==t["accepted"] and t["cohort"]=="CDVAE_MP20_P81_SINGLE_SNAPSHOT"
    stats={}
    for name in ("Train","Validation","Calibration"):
        y=l["y"][l[name]]
        stats[name]=dict(n=len(y),e_quantile=np.quantile(y[:,0],[0,.1,.5,.9,1]).tolist(),
          b_quantile=np.quantile(y[:,1],[0,.1,.5,.9,1]).tolist(),zero_b=int((y[:,1]==0).sum()))
    dump(C/"label_audit.json",dict(p26_n=len(old),sources={str(v):sha(v) for v in (p,ref,LABELS)},
        partition={str(k):v for k,v in c.items()},formal_dft_task_method_known=0,
        actual_model_supervision=t["cohort"],actual_provenance_fields=t["checked_keys"],scope=stats,
        normalization=dict(mean=l["loc"].tolist(),sd=l["scale"].tolist())))

def losses(net,x,y,p,mask,part=None):
    if part is None:
        logits=net_logits(net,x,p)
        use=y
    else:
        logits=net_logits(net,x,p)
        use=y.masked_fill(~part,-100)
    return F.cross_entropy(logits.transpose(1,2),use)

def branch(p,mask,name):
    q=p.clone()
    if name=="E":
        q[:,1]=mask[1]
    elif name=="B":
        q[:,0]=mask[0]
    elif name!="EB":
        raise ValueError(name)
    return q

def grad(loss,params,keep=False):
    return tuple(torch.zeros_like(p) if g is None else g.detach() for p,g in
             zip(params,torch.autograd.grad(loss,params,retain_graph=keep,allow_unused=True),strict=True))

def param_groups(names):
    out=defaultdict(list)
    for i,n in enumerate(names):
        out["ALL"].append(i)
        if not n.startswith(("head.","prop_nn.","sym_nn.")):
            out["BACKBONE"].append(i)
        if n.startswith(("tok_emb.","pos_emb","type_emb.")):
            out["EMBEDDING"].append(i)
        if n.startswith(("prop_nn.","sym_nn.","linear.","ln_f.")):
            out["CONDITION_FUSION"].append(i)
        if n.startswith("head."):
            out["HEAD"].append(i)
        ss=n.split(".")
        if ss[0].startswith("blocks_"):
            out[f"{ss[0]}/{ss[1]}"].append(i)
            if ".attn." in n:
                out["ATTENTION"].append(i)
            if ".mlp." in n:
                out["FFN"].append(i)
    return dict(out)

def compare(u,v,section):
    out={}
    for k,idx in section.items():
        a=torch.cat([u[j].reshape(-1) for j in idx])
        b=torch.cat([v[j].reshape(-1) for j in idx])
        x=float(a.norm())
        y=float(b.norm())
        dot=float(a@b)
        co=dot/(x*y) if x>0 and y>0 else None
        if co is not None:
            co=float(np.clip(co,-1.,1.))
        out[k]=dict(cos=co,g1_norm=x,g2_norm=y,norm_ratio=x/y if y else None)
    return out

def validation_batches(ref,raw,labels):
    size=len({composition(ref[i]["atoms"]) for i in labels["Validation"]})
    split=held(labels["Validation"],ref,size,"P253 audit plan")
    pivot=float(np.median(raw[labels["Train"],0]))
    categorized=defaultdict(list)
    for i in split:
        tag=(bool(raw[i,0]>=pivot),bool(raw[i,1]>.2))
        categorized[tag].append(i)
    out=[]
    for j,tag in enumerate(sorted(categorized)):
        ids=categorized[tag][:48]
        assert len(ids)==48
        for s in range(6):
            here=ids[s*8:s*8+8]
            out.append(dict(batch=f"{j}:{s}",region="E_high" if tag[0] else "E_low",
                gap="B_gt_0.2" if tag[1] else "B_le_0.2",indices=here,
                material=[ref[i]["id"] for i in here],composition=[ref[i]["composition"] for i in here]))
    assert len(out)==24
    return out

def epoch(net,step,ii,tok,ln,pp,mask,opt):
    x,y,p=tensors(ii,tok,ln,pp)
    combined_p=torch.cat([branch(p,mask,k) for k in TASKS])
    zz=net_logits(net,x.repeat(3,1),combined_p)
    ce=[]
    for pred in zz.chunk(3):
        ce.append(F.cross_entropy(pred.transpose(1,2),y))
    mean=torch.stack(ce).mean()
    opt.zero_grad(set_to_none=True)
    mean.backward()
    norm=torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
    assert torch.isfinite(norm) and torch.isfinite(mean)
    opt.step()
    return dict(step=step,total=float(mean.detach()),masked_energy=float(ce[0].detach()),
                masked_gap=float(ce[1].detach()),joint=float(ce[2].detach()),norm=float(norm),
                raw_sequence_tokens=int(ln[ii].sum()),model_token_exposure=3*int(ln[ii].sum()))

def semantic_mask(y):
    elem=torch.tensor(sorted(ar.ATOM_IDS),device=y.device)
    classids=torch.tensor(sorted(ar.rng_vocab[w] for w in ar.C2.labels),device=y.device)
    ep=torch.tensor(sorted(ar.rng_vocab[w] for w in ar.C2.indices),device=y.device)
    choices={"node":torch.isin(y,elem),"endpoint":torch.isin(y,ep),
        "translation":torch.isin(y,classids),"closure":y==ar.EOS}
    disjoint=sum(z.to(torch.int32) for z in choices.values())
    assert (disjoint[y!=-100]==1).all()
    return choices

def aux_fit(net,tok,ln,pp,indices):
    taps=[]
    h=net.ln_f.register_forward_hook(lambda m,x,v:taps.append(v))
    features=[]
    truths=[]
    with torch.no_grad():
        for idx in np.array_split(indices,24):
            x,y,p=tensors(idx,tok,ln,pp)
            net_logits(net,x,torch.zeros_like(p))
            v=taps.pop()[torch.arange(len(x)),torch.tensor(ln[idx])]
            features.append(torch.column_stack((v,torch.ones(len(v)))))
            truths.append(p)
    h.remove()
    X=torch.cat(features).double(); Y=torch.cat(truths).double()
    W=torch.linalg.solve(X.T@X+.1*torch.eye(X.shape[1],dtype=torch.float64),X.T@Y)
    return W.float()

def record_all(net,seed,step,batches,tok,ln,pp,mask,aux_idx):
    started=perf_counter()
    net.eval()
    params=tuple(p for p in net.parameters())
    groups=param_groups(n for n,p in net.named_parameters())
    sections={k:v for k,v in groups.items() if k in ("ALL","BACKBONE")}
    by_group=[]
    phases=[]
    cond=[]
    paired_g=[]
    responses=[]
    W=aux_fit(net,tok,ln,pp,aux_idx) if step==128 else None
    for row in batches:
        jj=row["indices"]
        x,y,p=tensors(jj,tok,ln,pp)
        meta=dict(seed=seed,step=step,batch=row["batch"],region=row["region"],gap=row["gap"],
                  structures=";".join(row["material"]),compositions=";".join(row["composition"]))
        new={a:branch(p,mask,a) for a in TASKS}
        outputs={a:net_logits(net,x,new[a]) for a in TASKS}
        q=semantic_mask(y)
        g={}
        for a in TASKS:
            loss=F.cross_entropy(outputs[a].transpose(1,2),y)
            g[a]=grad(loss,params,keep=(a!="EB"))
        paired_g.append((meta,g["E"],g["B"]))
        for tag,left,right,gs in (
            ("E_vs_B",g["E"],g["B"],groups),("E_vs_EB",g["E"],g["EB"],groups),
            ("B_vs_EB",g["B"],g["EB"],groups)):
            by_group.extend(meta|dict(task=tag,block=k,**v) for k,v in compare(left,right,gs).items())
        for stage,selection in q.items():
            if not selection.any():
                continue
            label=y.masked_fill(~selection,-100)
            zero=[]
            for a in ("E","B"):
                loss=F.cross_entropy(outputs[a].transpose(1,2),label)
                zero.append(grad(loss,params,keep=True))
            phases.extend(meta|dict(task="E_vs_B",semantic_phase=stage,active_tokens=int(selection.sum()),
                                     block=k,**v) for k,v in compare(*zero,sections).items())
        wrong_e=new["E"].clone()
        wrong_b=new["B"].clone()
        wrong_e[:,0]=p[:,0].roll(1)
        wrong_b[:,1]=p[:,1].roll(1)
        m_e=new["E"].clone();m_e[:,0]=0.
        m_b=new["B"].clone();m_b[:,1]=0.
        zz={"shuffle_E":(wrong_e,g["B"],True),"shuffle_B":(wrong_b,g["E"],False),
             "repeat_E":(new["E"],g["E"],True),"mean_E":(m_e,None,True),"mean_B":(m_b,None,False)}
        temporal={}
        record_loss={}
        for tag,(xprop,other,first) in zz.items():
            scalar=losses(net,x,y,xprop,mask)
            record_loss[tag]=float(scalar.detach())
            temporal[tag]=grad(scalar,params)
            if other is not None:
                u,v=(temporal[tag],other) if first else (other,temporal[tag])
                cond.extend(meta|dict(control=tag,block=k,**val) for k,val in compare(u,v,sections).items())
        cond.extend(meta|dict(control="mean_both",block=k,**val)
              for k,val in compare(temporal["mean_E"],temporal["mean_B"],sections).items())
        with torch.no_grad():
            responses.append(meta|dict(correct_E=float(F.cross_entropy(outputs["E"].transpose(1,2),y)),
              correct_B=float(F.cross_entropy(outputs["B"].transpose(1,2),y)),
              paired_E_wrong=record_loss["shuffle_E"],paired_B_wrong=record_loss["shuffle_B"],
              correct_full=float(F.cross_entropy(outputs["EB"].transpose(1,2),y)),
              interpretation="teacher forced sensitivity; no future structure attribute evaluation"))
        if W is not None:
            tap=[]
            hook=net.ln_f.register_forward_hook(lambda m,q,out:tap.append(out))
            net_logits(net,x,torch.zeros_like(p))
            states=tap.pop()[torch.arange(len(x)),torch.tensor(ln[jj])]
            hook.remove()
            pred=states@W[:-1] + W[-1]
            ge=grad(F.mse_loss(pred[:,0],p[:,0]),params,keep=True)
            gb=grad(F.mse_loss(pred[:,1],p[:,1]),params)
            by_group.extend(meta|dict(task="AUX_E_vs_AUX_B",block=k,**v) for k,v in compare(ge,gb,groups).items())
    for i,(meta,e,_) in enumerate(paired_g):
        next_meta,_,b=paired_g[(i+1)%len(paired_g)]
        cond.extend(meta|dict(control="different_minibatch",other_batch=next_meta["batch"],block=k,**v)
                   for k,v in compare(e,b,sections).items())
    print(seed,step,"24 paired gradients",perf_counter()-started,flush=True)
    return by_group,phases,cond,responses

def summarize(cos,controls,response):
    rng=np.random.default_rng(251255)
    core=[r for r in cos if r["block"]=="BACKBONE" and r["task"]=="E_vs_B"]
    assert all(r["cos"] is not None for r in core)
    ss=defaultdict(list)
    for r in core:
        ss[(r["seed"],r["step"])].append(r)
    small=[]
    vals=[]
    for (seed,step),rr in sorted(ss.items()):
        z=np.asarray([r["cos"] for r in sorted(rr,key=lambda r:r["batch"])])
        vals.append(z)
        n=len(z)
        small.append(dict(seed=seed,step=step,n=n,mean_cos=float(z.mean()),
              negative=float(np.mean(z<-.05)),positive=float(np.mean(z>.05)),
              neutral=float(np.mean(abs(z)<=.05)),min_cos=float(z.min())))
    batch_level=np.mean((np.asarray(vals)<-.05),axis=0)
    B=rng.integers(0,len(batch_level),size=(20000,len(batch_level)))
    interval=np.quantile(batch_level[B].mean(-1),[.025,.975]).tolist()
    control_stats={}
    for k in ("shuffle_E","shuffle_B","mean_both","repeat_E","different_minibatch"):
        zz=np.asarray([r["cos"] for r in controls if r["block"]=="BACKBONE" and r["control"]==k])
        control_stats[k]=dict(mean=float(zz.mean()),negative=float(np.mean(zz<-.05)),n=len(zz))
    frac=float(batch_level.mean())
    all_negative=float(np.mean(np.asarray(vals)<0))
    mid={}
    for tag in TASKS[:2]:
        dv=[r["paired_"+tag+"_wrong"]-r["correct_"+tag] for r in response]
        mid[tag]=float(np.mean(dv))
    gate=frac>=.3 and interval[0]>=.2 and min(r["negative"] for r in small)>=.3 and all(
        frac-control_stats[k]["negative"]>=.1 for k in ("shuffle_E","shuffle_B","mean_both")) and min(mid.values())>0
    out=dict(go=bool(gate),pooled_conflict=frac,ci95=interval,sign_negative_without_dead_zone=all_negative,
      stage=small,control_stats=control_stats,teacher_forced_label_response_nll_increase=mid,
      note="bootstrap clusters the 24 shared minibatch identities over all six seed-stage cells; conditional to these seeds")
    return out

def run():
    lock()
    cfg_threads(4)
    started=perf_counter()
    if (C/"label_audit.json").is_file():
        for file,h in load(C/"label_audit.json")["sources"].items():
            assert sha(Path(file))==h
    else:
        label_audit()
    arr=np.load(LABELS)
    pp=torch.tensor(properties(arr),dtype=torch.float32)
    tok,ln=ar.token_data()
    holder=list(read_rows())
    mask=(pp[arr["Train"]].min(0).values-4).tolist()
    assert all(np.min(pp[:,j].numpy())>mask[j] for j in range(2))
    batches=validation_batches(holder,arr["y"],arr)
    dump(C/"gco_task_receipt.json",dict(mask=mask,seeds=SEEDS,stages=STAGES,
          source_model_sha=sha(CP),batches=batches,adaptation="equal weight for E/B/EB"))
    trained_dir=D/"mask_adaptation"
    trained_dir.mkdir()
    aux_ids=held(arr["Train"],holder,384,"P253 aux train beta")
    all_cos=[];all_phase=[];all_cond=[];all_response=[]
    for seed in SEEDS:
        torch.manual_seed(seed)
        model=ar.load(CP,"cpu").train()
        opt=torch.optim.AdamW(model.parameters(),lr=2e-4)
        updates=plan(ln,arr["Train"],seed=seed,steps=128)
        history=[]
        dump(trained_dir/f"{seed}_schedule.json",updates)
        for step,ii in enumerate(updates,1):
            history.append(epoch(model,step,ii,tok,ln,pp,mask,opt))
            if step in STAGES:
                torch.save(model.state_dict(),trained_dir/f"{seed}_step{step}.pt")
                a,b,c,d=record_all(model,seed,step,batches,tok,ln,pp,mask,aux_ids)
                all_cos.extend(a);all_phase.extend(b);all_cond.extend(c);all_response.extend(d)
                model.train()
        write_csv(trained_dir/f"{seed}_learning.csv",history)
    main=[r for r in all_cos if r["block"]=="ALL"]
    # One source column for the switched mini-batch identity, empty in other controls.
    all_cond=[r|dict(other_batch=r.get("other_batch","")) for r in all_cond]
    write_csv(C/"P253_Gradient_Cosine.csv",main)
    write_csv(C/"P253_Layerwise_Conflict.csv",all_cos)
    write_csv(C/"P253_Token_Phase_Conflict.csv",all_phase)
    write_csv(C/"P253_Gradient_Norms.csv",[dict(seed=r["seed"],step=r["step"],batch=r["batch"],task=r["task"],
        block=r["block"],g1_norm=r["g1_norm"],g2_norm=r["g2_norm"],norm_ratio=r["norm_ratio"]) for r in all_cos])
    write_csv(C/"P253_Negative_Control.csv",all_cond)
    write_csv(C/"P253_Teacher_Forced_Condition_Response.csv",all_response)
    s=summarize(all_cos,all_cond,all_response)
    dump(C/"gco_gate.json",s|dict(seconds=perf_counter()-started,checkpoints={str(p.relative_to(ROOT)):sha(p)
           for p in trained_dir.glob("*.pt")},torch=torch.__version__))
    print("GCO",s,flush=True)

if __name__=="__main__":
    run()
