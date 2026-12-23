"""A matched local-edge infilling experiment for periodic graph edits."""
from collections import defaultdict,Counter
from copy import copy
from time import monotonic
import sys

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from core153 import *
from train_codec153 import CodecGPT,checked_guard
from codecs153 import C2,TOKENS,PAD,VOC,NATIVE,EOS,WINDOW,INDEX,valid_append
from sample_codec153 import sample,readouts
from mask30 import Masks,Prefix
from model141 import rng_vocab
from request_state_manager import stream
from voltage_graph import Graph,equivalent
from p141core import emit_gzip

AR=("ordinary_infill","periodic_neighborhood")
NEW=VOC-2
COT=VOC-3

def tg(tokens):
    first=next(j for j,x in enumerate(tokens) if x in INDEX)
    n=[TOKENS[x] for x in tokens[:first] if TOKENS[x] in C2.elements]
    plus={"o":0,"+":1,"-":-1}
    return Graph.from_edges(n,[(int(TOKENS[u]),int(TOKENS[v]),tuple(plus[x] for x in TOKENS[z]))
                               for u,v,z in zip(tokens[first:-1:3],tokens[first+1:-1:3],tokens[first+2:-1:3],strict=True)])

def choose(r):
    t=r["units"]
    batch=[j for j,x in enumerate(t) if len(x)==3]
    if len(batch)<2:return None
    idx=batch[int(identity("N02 masked edge|"+r["id"])[:12],16)%len(batch)]
    u,v,k=t[idx]
    zs=t[:idx]+t[idx+1:-1]
    m=[j for j,z in enumerate(zs) if len(z)==3]
    neigh=[i for i in m if u in zs[i][:2]]
    if not neigh or len(neigh)==len(m):return None
    raw_s=tuple(z for p in zs for z in p)
    mask=Masks(C2)
    h=valid_append(Prefix(C2),mask,raw_s,WINDOW)
    if h is None:return None
    res=valid_append(h,mask,(u,v,k,EOS),WINDOW-len(raw_s))
    if res is None or res.phase!="ended":return None
    before=tg(r["tokens"])
    after=tg(raw_s+(u,v,k,EOS))
    assert before==after or equivalent(before,after).verdict=="EQUAL"
    return dict(id=r["id"],comp=r["comp"],split=r["split"],system=r["system"],prop=r["prop"],u=u,v=v,image=k,
                masked_index=idx,units=zs,neighbors=neigh,edge_positions=m,original=r["tokens"],kept=raw_s,
                cif_sha=r["cif_sha"],seq_sha=r["seq_sha"],stored_target_attribute="original graph only")

def prepare():
    out=SEC[2]
    ok=[];bad=[]
    for r in gzip_rows(DATA/"codec_rows.jsonl.gz"):
        x=choose(r)
        if x is None:bad.append(dict(id=r["id"],comp=r["comp"],split=r["split"],status="no qualified bounded context"))
        else:ok.append(x)
    tab=[dict(id=r["id"],comp=r["comp"],split=r["split"],cif_sha=r["cif_sha"],native_seq_sha=r["seq_sha"],masked=r["masked_index"],
              retained_edges=len(r["edge_positions"]),boundary=len(r["neighbors"]),anchor=TOKENS[r["u"]]) for r in ok]
    for k in ("Train","Validation","Calibration"):assert len({j["comp"] for j in ok if j["split"]==k})>=160
    table(out/"Data_Manifest.csv",tab)
    table(out/"ineligible_rows.csv",bad)
    emit_gzip(DATA/"edit_rows.jsonl.gz",ok)
    save(out/"edit_preflight.json",dict(data_status="PASS",admissible=len(ok),ineligible=len(bad),counts=Counter(r["split"] for r in ok),
          exact_original_E2_roundtrip=len(ok),pbc_signed_voltage_semantics="P10 Graph E2 compares changes, occurrence lists and each input edge label retained separately",
          original_attrs_bound_to_true_graph_only=True,c2_full_token_replay=True,shared_group_partition=True))
    print(len(ok),len(bad),flush=True)

def sampleset(rows):
    nn=len(rows)
    xx=np.full((nn,WINDOW,3),PAD,dtype=np.int16)
    uu=np.zeros((nn,WINDOW),dtype=np.bool_);aa=np.zeros_like(uu)
    c=np.zeros((nn,2),dtype=np.float32);t=np.zeros(nn,dtype=np.int64);lab=np.zeros((nn,2),dtype=np.int64);q=np.zeros(nn,dtype=np.int64)
    for i,r in enumerate(rows):
        xx[i,0,0]=NEW
        for j,unit in enumerate(r["units"],1):xx[i,j,:len(unit)]=unit
        q[i]=len(r["units"])+1;xx[i,q[i],0]=r["u"]
        uu[i,1+np.asarray(r["neighbors"])]=1
        aa[i,1+np.asarray(r["edge_positions"])]=1
        c[i]=r["prop"];t[i]=SYSTEMS.index(r["system"]);lab[i]=[r["v"],r["image"]]
    return xx,uu,aa,c,t,lab,q

def xfer(ds,ix,device):
    x,q1,q2,c,t,l,k=ds
    n=int(k[ix].max())+1
    return (torch.as_tensor(x[ix,:n],device=device,dtype=torch.long),torch.as_tensor(q1[ix,:n],device=device),torch.as_tensor(q2[ix,:n],device=device),
        torch.as_tensor(c[ix],device=device),torch.as_tensor(t[ix],device=device),torch.as_tensor(l[ix],device=device),torch.as_tensor(k[ix],device=device))

def hidden(m,ds,mode):
    x,q1,q2,c,t,y,ix=ds
    z,_=m(x,m.encode_condition(c,t))
    mask=q1 if mode=="periodic_neighborhood" else q2
    assert bool(mask.any(-1).all())
    f=(z*mask[...,None]).sum(1)/mask.sum(1,keepdim=True)
    b=z[torch.arange(len(z),device=z.device),ix]
    return m.norm(b+.5*f)

def val(m,epoch,data,mode):
    pred=[];acc=[];truth=[]
    m.eval()
    with torch.inference_mode():
        for i in range(0,len(data[0]),64):
            q=xfer(data,np.arange(i,min(i+64,len(data[0]))),"cuda")
            h=hidden(m,q,mode)
            p=m.distribution(h,NATIVE)
            k=p.argmax(-1)
            o=m.distribution(m.substate(h,k,2),NATIVE).argmax(-1)
            gold=q[-2]
            acc.extend(torch.stack([k==gold[:,0],o==gold[:,1]],dim=-1).cpu().numpy().tolist())
    a=np.asarray(acc)
    return dict(arm=mode,epoch=epoch,n=len(a),endp=float(a[:,0].mean()),image=float(a[:,1].mean()),edge=float(a.all(1).mean()))

def fit(mode,rows,test,guard):
    data=sampleset(rows);hold=sampleset(test);ts=monotonic()
    tdir=DATA/"edit_training"/mode;tdir.mkdir(parents=True)
    torch.manual_seed(153202);m=CodecGPT().cuda()
    optim=torch.optim.AdamW(m.parameters(),lr=.0006,betas=(.9,.95),weight_decay=.01)
    rng=np.random.default_rng(153202)
    allcur=[]
    nsteps=0;nn=0;n_tok=0
    top=None;spec=[]
    for epoch in range(6):
        start=monotonic()
        m.train()
        if epoch:
            ix=rng.permutation(len(rows))
            for j in range(0,len(ix),64):
                guard.check()
                q=xfer(data,ix[j:j+64],"cuda")
                optim.zero_grad(set_to_none=True)
                with torch.autocast("cuda",torch.bfloat16):
                    h=hidden(m,q,mode)
                    y=q[-2]
                    a=m.distribution(h,NATIVE)
                    b=m.distribution(m.substate(h,y[:,0],2),NATIVE)
                    loss=F.cross_entropy(a,y[:,0])+F.cross_entropy(b,y[:,1])
                loss.backward()
                grad=torch.nn.utils.clip_grad_norm_(m.parameters(),1.,error_if_nonfinite=True)
                optim.step();nn+=len(y);nsteps+=1;n_tok+=q[0].shape[0]*q[0].shape[1]
                torch.cuda.synchronize()
                spec.append(dict(epoch=epoch,step=nsteps,loss=float(loss.detach()),grad=float(grad),seen=nn,padded_backbone_positions=n_tok))
        score=val(m,epoch,hold,mode)
        checkpoint=tdir/f"epoch_{epoch:02d}.pt"
        torch.save(m.state_dict(),checkpoint)
        score.update(path=str(checkpoint),sha256=sha(checkpoint),seconds=monotonic()-start,train_seen=nn,steps=nsteps,
                     padded_backbone_positions=n_tok,nparam=sum(p.numel() for p in m.parameters()))
        allcur.append(score)
        print(mode,epoch,score["edge"],nsteps,flush=True)
        if top is None or top["edge"]<score["edge"]:top=score
    table(tdir/"curves.csv",allcur);table(tdir/"updates.csv",spec)
    save(tdir/"receipt.json",dict(best=top,wall=monotonic()-ts,seed=153202,arm=mode))
    m.load_state_dict(torch.load(top["path"],map_location="cpu",weights_only=True),strict=True)
    return m.eval(),top["sha256"]

def make_panel(rs):
    panel=[];q=[]
    for r in sorted(rs,key=lambda v:identity("N02 free edit|"+v["id"])):
        if r["comp"] in {x["composition"] for x in panel}:continue
        t=r["original"]
        i=next(j for j,x in enumerate(t) if x in INDEX)
        c=tuple(t[:i])+(rng_vocab["0"],)
        sym=[TOKENS[v] for v in t[:i] if TOKENS[v] in C2.elements]
        if len(sym)<3 or len(r["edge_positions"])<8:continue
        assert valid_append(Prefix(C2),Masks(C2),c,WINDOW) is not None
        panel.append(dict(target_id=r["id"],target=r["prop"][0],reference_gap=r["prop"][1],system=r["system"],prompt=c,prompt_sha256=identity(repr(c)),
                         composition=r["comp"],atom_symbols=sym,cif_sha=r["cif_sha"],source_label_stage="authentic MP20 reference target used as known edit anchor"))
        q.append(r)
        if len(q)==16:break
    assert len(panel)==16
    return panel,q

@torch.inference_mode()
def edit_generation(arm,m,weight,panel,records,guard):
    raw_rows=list(readouts(panel,8,"edit_pilot",arm))
    seek=[];allrows=[]
    t0=monotonic()
    for i,(z,row) in enumerate(zip(panel,records,strict=True)):
        guard.check()
        mask=Masks(C2);st=valid_append(Prefix(C2),mask,row["kept"],WINDOW)
        p0=valid_append(st,mask,[row["u"]],WINDOW-len(row["kept"]))
        assert p0 is not None
        legal2=mask.allowed_ids(p0,WINDOW-len(row["kept"])-1)
        if m is not None:
            h=hidden(m,xfer(sampleset([row]),np.array([0]),"cuda"),arm)
            log=m.distribution(h,NATIVE)[0].cpu().numpy()
        else:log=np.zeros(NATIVE)
        stime=monotonic()
        for r in raw_rows[i*8:(i+1)*8]:
            uniforms=stream(r)
            v=sample(log,legal2,float(uniforms[0])) if m is not None else sorted(legal2)[min(len(legal2)-1,int(uniforms[0]*len(legal2)))]
            p1=valid_append(p0,mask,[v],WINDOW-len(row["kept"])-1);assert p1 is not None
            allowable=mask.allowed_ids(p1,WINDOW-len(row["kept"])-2)
            if m is not None:
                x=m.substate(h,torch.tensor([v],device="cuda"),2)
                s=m.distribution(x,NATIVE)[0].cpu().numpy()
            else:s=np.zeros(NATIVE)
            im=sample(s,allowable,float(uniforms[1])) if m is not None else sorted(allowable)[min(len(allowable)-1,int(uniforms[1]*len(allowable)))]
            final=tuple(row["kept"])+(row["u"],v,im,EOS)
            tmp=valid_append(p1,mask,[im,EOS],WINDOW-len(row["kept"])-2)
            good=tmp is not None and tmp.phase=="ended"
            if good:
                ans=equivalent(tg(row["original"]),tg(final)).verdict
                assert ans in ("EQUAL","DIFFERENT","UNKNOWN")
            else:ans="UNAVAILABLE"
            r.update(record_id=arm+":"+r["request_id"],policy=arm,checkpoint_sha256=weight,logical_tokens=len(final),
                  source_edit_id=row["id"],source_cif_sha=row["cif_sha"],edge_recovered=ans=="EQUAL",
                  E2_relation=ans,completion_s=monotonic()-stime,terminal="EOS_FINISHED" if good else "DEAD_PREFIX",
                  readout_status="OK" if good else "DEAD_PREFIX",token_ids=final,
                  slices=" ".join(TOKENS[t] for t in final[:-1]) if good else "")
            seek.append(dict(request=r["record_id"],original_seq_sha=row["seq_sha"],u=TOKENS[row["u"]],v=TOKENS[v],image=TOKENS[im],E2=ans))
            allrows.append(r)
    table(SEC[2]/f"{arm}_transition_trace.csv",seek)
    out=DATA/"edit_pilot"
    save(out/f"{arm}_outputs.json",allrows)
    save(out/f"{arm}_receipt.json",dict(arm=arm,weight=weight,requests=len(allrows),wall_s=monotonic()-t0,E2=Counter(r["E2_relation"] for r in allrows)))

def main(lease):
    guard=checked_guard(lease)
    assert read(SEC[2]/"edit_preflight.json")["data_status"]=="PASS"
    cohort=list(gzip_rows(DATA/"edit_rows.jsonl.gz"))
    tr=[r for r in cohort if r["split"]=="Train"]
    val0=sorted((r for r in cohort if r["split"]=="Validation"),key=lambda q:identity("N02 val|"+q["id"]))[:512]
    cl=[r for r in cohort if r["split"]=="Calibration"]
    assert not ({r["comp"] for r in tr}&{r["comp"] for r in val0+cl})
    samples,rr=make_panel(cl)
    save(MAN/"edit_panel.json",samples)
    (DATA/"edit_pilot").mkdir()
    edit_generation("random_edit",None,identity("untrained legal random edits"),samples,rr,guard)
    for m in AR:
        model,h=fit(m,tr,val0,guard)
        edit_generation(m,model,h,samples,rr,guard)
        del model
    import infer146
    from condition141 import setup
    infer146.DATA=DATA
    model,g,c,w=setup("cuda","CURRENT_C2",INIT)
    infer146.decode(guard,model,g,c,INIT|{"sha256":w,"seed":9301},samples,("center",),("C2",),8,"CURRENT","edit_pilot")
    save(MAN/"edit_inference_done.json",dict(requests=len(samples)*8*4,status="PASS"))
if __name__=="__main__":
    prepare() if sys.argv[1]=="prepare" else main(sys.argv[1])
