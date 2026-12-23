"""Budget-matched scratch Transformer for native, BPE and factorized C2 events."""
from collections import defaultdict
from contextlib import nullcontext
import math
import os
from pathlib import Path
from time import monotonic
import sys

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from core153 import *
from codecs153 import (BOS,EOS,NATIVE,PAD,VOC,INDEX,WINDOW)

ARCH={"width":192,"layers":4,"heads":6,"ff":768,"context":416}
ARMS=("native","bpe","event")


class Block(nn.Module):
    def __init__(self,d,heads,ff):
        super().__init__()
        self.h=heads;self.d=d
        self.norm1=nn.LayerNorm(d);self.norm2=nn.LayerNorm(d)
        self.qkv=nn.Linear(d,3*d);self.o=nn.Linear(d,d)
        self.ff=nn.Sequential(nn.Linear(d,ff),nn.GELU(),nn.Linear(ff,d))
    def forward(self,x,kv=None,incremental=False):
        b,t,d=x.shape
        q,k,v=self.qkv(self.norm1(x)).view(b,t,3,self.h,d//self.h).permute(2,0,3,1,4).unbind()
        if kv is not None:
            k=torch.cat((kv[0],k),dim=2)
            v=torch.cat((kv[1],v),dim=2)
        y=F.scaled_dot_product_attention(q,k,v,is_causal=not incremental)
        x=x+self.o(y.transpose(1,2).reshape(b,t,d))
        return x+self.ff(self.norm2(x)),(k,v) if incremental else None


class CodecGPT(nn.Module):
    def __init__(self):
        super().__init__()
        d=ARCH["width"]
        self.token=nn.Embedding(VOC,d,padding_idx=PAD)
        self.pos=nn.Embedding(ARCH["context"],d)
        self.cond=nn.Linear(2+len(SYSTEMS),d)
        self.blocks=nn.ModuleList(Block(d,ARCH["heads"],ARCH["ff"]) for _ in range(ARCH["layers"]))
        self.norm=nn.LayerNorm(d)
        self.apply(self.reset)
        with torch.no_grad():self.token.weight[PAD].zero_()
    def reset(self,module):
        if isinstance(module,(nn.Linear,nn.Embedding)):
            nn.init.normal_(module.weight,std=.02)
            if getattr(module,"bias",None) is not None:nn.init.zeros_(module.bias)
    def encode_condition(self,props,systems):
        return self.cond(torch.cat((props,F.one_hot(systems,num_classes=len(SYSTEMS)).float()),-1))
    def forward(self,units,cond,kv=None,offset=0,incremental=False):
        a,b,c=units.unbind(-1)
        z=self.token(a)+torch.roll(self.token(b),shifts=64,dims=-1)+torch.roll(self.token(c),shifts=128,dims=-1)
        steps=torch.arange(offset,offset+z.shape[1],device=z.device)
        z=z+self.pos(steps)[None]+cond[:,None]
        new=[]
        for j,block in enumerate(self.blocks):
            z,y=block(z,kv[j] if kv else None,incremental)
            if incremental:new.append(y)
        return self.norm(z),new
    def distribution(self,z,width):
        return F.linear(z,self.token.weight[:width])
    def substate(self,h,u,field):
        return h+.75*torch.tanh(torch.roll(self.token(u),64*field,dims=-1))


def encoded(row,arm):
    if arm=="event":return [tuple(x)+(PAD,)*(3-len(x)) for x in row["units"]]
    return [(x,PAD,PAD) for x in row["tokens"] if x is not None] if arm=="native" else [(x,PAD,PAD) for x in row["bpe"]]


def arrays(rows,arm):
    n=len(rows)
    seq=np.full((n,WINDOW,3),PAD,dtype=np.int16)
    prop=np.empty((n,2),dtype=np.float32)
    sy=np.empty(n,dtype=np.int64)
    lens=np.empty(n,dtype=np.int32)
    orig=np.empty(n,dtype=np.int32)
    for i,r in enumerate(rows):
        t=encoded(r,arm);seq[i,:len(t)]=t;prop[i]=r["prop"];sy[i]=SYSTEMS.index(r["system"])
        lens[i]=len(t);orig[i]=len(r["tokens"])
    return seq,prop,sy,lens,orig


def batchitems(tm,j,arm,width,device):
    t,p,s,n,raw_n=tm
    ll=int(n[j].max())
    y=torch.as_tensor(t[j,:ll].copy(),dtype=torch.long,device=device)
    x=torch.full_like(y,PAD); x[:,0,0]=VOC-2;x[:,1:]=y[:,:-1]
    c=torch.as_tensor(p[j],device=device)
    s=torch.as_tensor(s[j],device=device)
    return x,y,c,s,int(n[j].sum()),int(raw_n[j].sum())


def loss(model, items, width,arm):
    x,y,c,s,ns,nr=items
    h,_=model(x,model.encode_condition(c,s))
    a,b,k=y.unbind(-1)
    scores=model.distribution(h,width)
    primary=F.cross_entropy(scores.float().flatten(0,1),a.flatten(),ignore_index=PAD,reduction="sum")
    edge_n=0;edge_correct=0
    if arm=="event":
        m=b!=PAD
        v=h[m]
        if v.numel():
            eu=model.substate(v,a[m],1)
            eb=model.distribution(eu,width)
            ec=model.distribution(model.substate(eu,b[m],2),width)
            primary=primary+F.cross_entropy(eb.float(),b[m],reduction="sum")+F.cross_entropy(ec.float(),k[m],reduction="sum")
            edge_n=int(m.sum())
            edge_correct=int(((scores.argmax(-1)[m]==a[m])&(eb.argmax(-1)==b[m])&(ec.argmax(-1)==k[m])).sum())
    return primary/nr,(float(primary.detach()),nr,ns,a.shape[0],edge_n,edge_correct)


@torch.inference_mode()
def val(model,a,width,arm):
    model.eval()
    nll=raw=compressed=ne=edge=exact=0
    for j in range(0,len(a[0]),64):
        _,st=loss(model,batchitems(a,np.arange(j,min(j+64,len(a[0]))),arm,width,"cuda"),width,arm)
        l,n,s,b,e,c=st;nll+=l;raw+=n;compressed+=s;ne+=b;edge+=e;exact+=c
    return dict(native_token_scaled_nll=nll/raw,sequence_nll=nll/ne,validation_sequences=ne,edge_accuracy=exact/edge if edge else None,
                validation_native_tokens=raw,validation_backbone_tokens=compressed)


def pretrain(arm,train,valid,guard,spans):
    width=len(spans) if arm=="bpe" else NATIVE
    torch.manual_seed(153740)
    torch.cuda.manual_seed(153740)
    npg=np.random.default_rng(153740)
    m=CodecGPT().cuda()
    opt=torch.optim.AdamW(m.parameters(),lr=.0006,betas=(.9,.95),weight_decay=.01)
    dest=DATA/"codec_training"/arm
    dest.mkdir(parents=True)
    init=dest/"initial.pt"
    torch.save(m.state_dict(),init)
    val_table=[]
    uu=exposure=raws=compressed=nominal=0
    begin=monotonic()
    best=None
    dtrain=arrays(train,arm);dval=arrays(valid,arm)
    budget=8
    with (dest/"updates.jsonl").open("x",buffering=1) as log:
        import json
        for ep in range(budget+1):
            t0=monotonic()
            guard.check()
            if ep:
                # A single shuffled master tape per epoch, identical across arms.
                tape=npg.permutation(len(train))
                # Fixed raw length bucketing within batches of 768, shared across codecs.
                for k in range(0,len(tape),768):
                    indices=tape[k:k+768]
                    indices=indices[np.argsort(dtrain[-1][indices],kind="stable")]
                    for j in range(0,len(indices),64):
                        cs=indices[j:j+64]
                        it=batchitems(dtrain,cs,arm,width,"cuda")
                        uu+=1
                        m.train()
                        opt.zero_grad(set_to_none=True)
                        lr=.0006*min(1.,uu/80)*(.15+.85*.5*(1+math.cos(math.pi*(ep-1)/budget)))
                        for pg in opt.param_groups:pg["lr"]=lr
                        now=monotonic()
                        with torch.autocast("cuda",torch.bfloat16):
                            v,z=loss(m,it,width,arm)
                        v.backward()
                        grad=float(torch.nn.utils.clip_grad_norm_(m.parameters(),1.,error_if_nonfinite=True))
                        opt.step()
                        torch.cuda.synchronize()
                        exposure+=z[3];raws+=z[1];compressed+=z[2]
                        nominal+=it[0].shape[0]*it[0].shape[1]
                        log.write(json.dumps(dict(step=uu,epoch=ep,loss_native=float(v.detach()),gpu_loop_s=monotonic()-now,
                           structures=exposure,native_tokens=raws,backbone_units=compressed,padded_backbone_positions=nominal,gradient=grad,lr=lr),allow_nan=False)+"\n")
                        if uu%24==0:guard.check()
            stat=val(m,dval,width,arm)
            isbetter=best is None or stat["sequence_nll"]<best["sequence_nll"]
            if isbetter or ep in (0,1,2,4,8):
                p=dest/f"epoch_{ep:02d}.pt"
                torch.save(dict(model=m.state_dict(),arm=arm,arch=ARCH,epoch=ep,step=uu,native_tokens=raws),p)
                hh=sha(p)
            else:p=hh=None
            row=dict(model=arm,epoch=ep,step=uu,structures_exposed=exposure,native_tokens=raws,
                     actual_backbone_units=compressed,padded_backbone_positions=nominal,epoch_s=monotonic()-t0,
                     checkpoint=str(p) if p else None,checkpoint_sha256=hh,**stat)
            val_table.append(row)
            if isbetter:best=row
            print(arm,ep,uu,exposure,round(stat["sequence_nll"],2),round(monotonic()-begin,2),flush=True)
    table(dest/"training_curves.csv",val_table)
    save(dest/"receipt.json",dict(arm=arm,params=sum(p.numel() for p in m.parameters()),architecture=ARCH,
        initialized=sha(init),train_seed=153740,best=best,fit_wall_s=monotonic()-begin,true_native_units=raws,backbone_units=compressed,structures_exposed=exposure))


def checked_guard(lease):
    import train141
    train141.ROOT=ROOT
    guard=train141.GpuGuard(lease,allow_own=False)
    assert not guard.lk["idle_resident_pids"]
    assert str(torch.cuda.get_device_properties(0).uuid) in (guard.uuid,guard.uuid.removeprefix("GPU-"))
    torch.set_num_threads(1)
    return guard


def main(lease):
    guard=checked_guard(lease)
    s=SEC[7]
    gate=read(s/"codec_gate.json")
    assert gate["main_raw_saved"]>.25 and gate["roundtrips_per_codec"]==gate["c2_replay"]
    rows=list(gzip_rows(DATA/"codec_rows.jsonl.gz"))
    tr=[r for r in rows if r["split"]=="Train"]
    va=sorted((r for r in rows if r["split"]=="Validation"),key=lambda r:identity("N07_validation|"+r["id"]))[:512]
    assert not ({r["comp"] for r in tr}&{r["comp"] for r in va})
    spans=read(s/"bpe_expansions.json")
    save(MAN/"codec_training_data_identity.json",dict(tr=len(tr),va=len(va),val_id=[r["id"] for r in va],
           manifest_sha=sha(s/"Data_Manifest.csv"),corpus_sha=sha(DATA/"codec_rows.jsonl.gz"),metric="NLL per exact original structure sequence"))
    for arm in ARMS:pretrain(arm,tr,va,guard,spans)
    assert len({read(DATA/"codec_training"/a/"receipt.json")["params"] for a in ARMS})==1
    save(MAN/"codec_training_done.json",dict(status="PASS",trainers=list(ARMS)))

if __name__=="__main__":main(sys.argv[1])
