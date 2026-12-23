"""Compute-matched small-sequence pilots of five published architecture mechanisms."""
from argparse import ArgumentParser
import ast
import csv
from fractions import Fraction
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
from time import perf_counter
import sys

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

SYSTEMS=("triclinic","monoclinic","orthorhombic","tetragonal","trigonal","hexagonal","cubic")
BASE=("dense","retention","local-recurrent","gated-linear","diff","causal-conv","sequence-weight")
def element_token(t):
    return t.isalpha() and t[0].isupper() and (len(t)==1 or len(t)==2 and t[1].islower())


def cmp(words):
    elements=[s for s in words if element_token(s)]
    return tuple(sorted((z,Fraction(elements.count(z),len(elements))) for z in set(elements)))


def affine_scan(x,gate):
    for k in (1,2,4,8,16,32,64,128,256):
        if k>=x.shape[-2]:
            break
        x=torch.cat((x[...,:k,:],x[...,k:,:]+gate[...,k:,:]*x[...,:-k,:]),dim=-2)
        gate=torch.cat((gate[...,:k,:],gate[...,k:,:]*gate[...,:-k,:]),dim=-2)
    return x


class Block(nn.Module):
    def __init__(self,d,mode):
        super().__init__()
        self.mode=mode
        self.norm1=nn.LayerNorm(d)
        self.norm2=nn.LayerNorm(d)
        self.qkv=nn.Linear(d,d*3)
        self.out=nn.Linear(d,d)
        self.ff=nn.Sequential(nn.Linear(d,3*d),nn.GELU(),nn.Linear(3*d,d))
        if mode=="causal-conv":
            self.conv=nn.Conv1d(d,d,3,groups=d)

    def forward(self,x):
        b,t,d=x.shape
        z=self.norm1(x)
        q,k,v=self.qkv(z).reshape(b,t,3,4,d//4).permute(2,0,3,1,4)
        pos=torch.arange(t,device=x.device)
        diff=pos[:,None]-pos[None,:]
        mode=self.mode
        if mode=="retention":
            decay=torch.tensor([.90,.96,.98,.99],device=x.device)[None,:,None,None]
            damp=decay**diff.clamp_min(0)
            a=(q@k.transpose(-1,-2))*damp.to(q.dtype)/np.sqrt(d//4)
            a=a.masked_fill(diff<0,0.)
            norm=a.float().square().sum(dim=-1,keepdim=True).clamp_min(1).sqrt()
            y=(a@v)/norm.to(a.dtype)
        elif mode=="local-recurrent":
            mask=(diff>=0)&(diff<16)
            hot=F.scaled_dot_product_attention(q,k,v,attn_mask=mask)
            gate=(.78+.20*torch.sigmoid(k.mean(-1,keepdim=True))).to(v.dtype)
            recurrent=affine_scan((1-gate)*v,gate)
            y=.5*(hot+recurrent)
        elif mode=="gated-linear":
            gate=F.logsigmoid(k.to(torch.float32).mean(-1)-(-3.)).cumsum(-1)
            damp=(gate[:,:,:,None]-gate[:,:,None,:]).clamp_max(0).exp().to(q.dtype)
            q,k=F.elu(q)+1,F.elu(k)+1
            a=(q@k.transpose(-1,-2))*damp
            a=a.masked_fill(diff<0,0.)
            y=(a/a.sum(dim=-1,keepdim=True).clamp_min(1e-5))@v
        elif mode=="diff":
            q1,q2=q.chunk(2,dim=-1)
            k1,k2=k.chunk(2,dim=-1)
            y=F.scaled_dot_product_attention(q1,k1,v,is_causal=True)-.5*F.scaled_dot_product_attention(q2,k2,v,is_causal=True)
        else:
            y=F.scaled_dot_product_attention(q,k,v,is_causal=True)
        x=x+self.out(y.transpose(1,2).reshape(b,t,d))
        if mode=="causal-conv":
            x=x+.25*self.conv(F.pad(z.transpose(1,2),(2,0))).transpose(1,2)
        return x+self.ff(self.norm2(x))


class Net(nn.Module):
    def __init__(self,n,mode,d=128):
        super().__init__()
        self.mode=mode
        self.embed=nn.Embedding(n,d)
        self.pos=nn.Parameter(torch.randn(418,d)*.02)
        self.prop=nn.Linear(1,d)
        self.sym=nn.Embedding(7,d)
        self.layers=nn.Sequential(*(Block(d,mode) for _ in range(3)))
        self.head=nn.Sequential(nn.LayerNorm(d),nn.Linear(d,n))
        if mode in ("shared-lora","split-lora"):
            widths=(8,) if mode=="shared-lora" else (4,4)
            self.adapters=nn.ModuleList(nn.Sequential(nn.Linear(d,width,bias=False),nn.Linear(width,d,bias=False))
                                        for width in widths)
            for adapter in self.adapters:
                nn.init.zeros_(adapter[-1].weight)

    def forward(self,tokens,p,s):
        pc,sc=self.prop(p),self.sym(s)
        if self.mode in ("shared-lora","split-lora"):
            pc=pc+self.adapters[0](pc)
            sc=sc+self.adapters[-1](sc)
        x=torch.cat((pc[:,None],sc[:,None],self.embed(tokens)),dim=1)
        x=self.layers(x+self.pos[:x.shape[1]])
        return self.head(x[:,2:])


def frozen_funcs(repo):
    archive=repo/"archive/project"
    found=[]
    for name,path in (
      ("filtered",archive/"p15_20261122/src/infer.py"),
      ("draw",next((archive/"experiments").glob("P107_*/src/benchmark.py")))
    ):
        found.append(next(n for n in ast.parse(path.read_bytes()).body if getattr(n,"name",None)==name))
    d=dict(torch=torch,softmax=torch.softmax)
    exec(compile(ast.Module(body=found,type_ignores=[]),"frozen_sampling","exec"),d)
    return d["filtered"],d["draw"]


def csv_write(path,rows):
    with path.open("w") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)


def frozen_teacher(ref,n):
    from pathlib import Path
    w=ref.parent/"weights"
    cp=w/"mattergpt-p115-mle-seed9301-step2000.pt"
    manifest={name:sha for sha,name in (line.split() for line in (w/"SHA256SUMS").read_text().splitlines())}
    assert sha256(cp.read_bytes()).hexdigest()==manifest[cp.name]
    code=ref/"MatterGPT/1_train_generate/model.py"
    assert sha256(code.read_bytes()).hexdigest()=="706e9651c0bf704d001d508593deec5cb0b85416605f2553738e3bf7745464cc"
    spec=importlib.util.spec_from_file_location("teacher_mattergpt_wave2",code)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    model=module.MatterGPT(module.MatterGPTConfig(vocab_size=n,block_size=415,n_layer=8,n_head=8,n_embd=512,
                                                sym_dim=7,num_props=1))
    state=torch.load(cp,map_location="cpu",weights_only=True)
    assert state["seed"]==9301 and state["arm"]=="MLE" and state["step"]==2000
    model.load_state_dict({k.removeprefix("base."):v for k,v in state["model"].items()},strict=True)
    model=model.eval().to("cuda")
    def predict(x,p,s):
        return model(x,prop=p,sym=F.one_hot(s,7).float())[0]
    return predict


def centered(x):
    z=x.float()
    return z-z.mean(dim=-1,keepdim=True)


def main():
    p=ArgumentParser()
    for name in ("repo","reference","roster","out"):
        p.add_argument(name,type=Path)
    p.add_argument("--steps",type=int,default=360)
    select=p.add_mutually_exclusive_group()
    select.add_argument("--extensions",action="store_true")
    select.add_argument("--teacher-response",action="store_true")
    a=p.parse_args()
    a.out.mkdir(parents=True)
    e=a.repo/"archive/project/experiments"
    ref=a.reference/"local_runs/run-fetch-resumed/assets/SLICES-v4.0.2"
    sys.path[:0]=[str(e/"P30_constrained_curriculum/src"),str(a.repo/"archive/project/p15_20261122/src"),str(ref/"src")]
    from constraints import Grammar
    from mask30 import Masks,Prefix
    vp=next(e.glob("P100_*/manifests/vocabulary.json"))
    assert sha256(vp.read_bytes()).hexdigest()=="55027afe9651cf41aa0736e58649a942cd8147cde0ebe054c00b05650a281001"
    vocab=json.loads(vp.read_bytes())
    grammar=Grammar(vocab); masker=Masks(grammar); filtered,draw=frozen_funcs(a.repo)
    device="cuda"
    rng=np.random.default_rng(481605)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.backends.cuda.matmul.fp32_precision="ieee"
    bos,eos=vocab[">"],vocab["<"]
    roster=json.loads(a.roster.read_bytes())
    protected={cmp(row["raw"].split()) for row in roster}
    for path in (a.repo/"experiments/GPU_RECON_4090/datasets").glob("D_*.local.json"):
        if "stress" not in path.name:
            protected.update(cmp(row["raw"].split()) for row in json.loads(path.read_bytes()))
    db=a.reference/"recovery_assets/restored/data/splits"
    def load(name,held):
        out=[]
        with (db/f"{name}.csv").open() as f:
            for row in csv.DictReader(f):
                words=row["SLICES"].split()
                skill=cmp(words)
                if len(words)+2<=148 and all(t in vocab for t in words) and skill not in held:
                    out.append(([bos]+[vocab[t] for t in words]+[eos],float(row["formation_energy_per_atom"]),
                                SYSTEMS.index(row["crystal_system"]),skill))
        return sorted(out,key=lambda x:len(x[0]))
    train=load("train",protected)
    val=load("val",{r[-1] for r in train}|protected)
    assert len(train)>120 and len(val)>30
    ids=rng.choice(len(val),size=min(64,len(val)),replace=False)
    val=[val[i] for i in ids]
    batches=[]
    for _ in range(a.steps):
        start=int(rng.integers(len(train)-40))
        batches.append((rng.choice(40,size=12,replace=False)+start).tolist())
    def encode(rows):
        size=max(len(r[0]) for r in rows)-1
        x=np.full((len(rows),size),eos,np.int64)
        y=np.full_like(x,-100)
        for k,(tokens,*_) in enumerate(rows):
            x[k,:len(tokens)-1]=tokens[:-1]
            y[k,:len(tokens)-1]=tokens[1:]
        return (torch.tensor(x,device=device),torch.tensor(y,device=device),
                torch.tensor([[r[1]] for r in rows],device=device,dtype=torch.float32),torch.tensor([r[2] for r in rows],device=device))
    @torch.inference_mode()
    def generate(net,target,seed):
        words=target["raw"].split()
        i=next(i for i,w in enumerate(words) if w.isdecimal())
        ctx=words[:i]+["0"]
        state=Prefix(grammar)
        for word in ctx: state.append(word)
        tape=np.random.default_rng(seed).random(416)
        seq=[bos]+[vocab[w] for w in ctx]
        f=torch.tensor([[target["property"]]],device=device,dtype=torch.float32)
        ys=torch.tensor([SYSTEMS.index(target["phase"])],device=device)
        for length in range(len(seq),416):
            legal=masker.allowed_ids(state,416-length)
            if not legal:return "",False,"DEAD_END"
            score=net(torch.tensor([seq],device=device),f,ys)[0,-1]
            mask=torch.full_like(score,-torch.inf)
            mask[list(legal)]=score[list(legal)]
            prob=torch.softmax(filtered(mask[None,:]/.9,50,.9),dim=-1)
            picked=int(draw(prob,torch.tensor([tape[length-1]],device=device,dtype=torch.float64))[0])
            if picked==eos:
                text=" ".join(grammar.itos[t] for t in seq[1:])
                return text,bool(grammar.native(text)),"EOS"
            state.append(grammar.itos[picked]);seq.append(picked)
        return "",False,"LIMIT"
    results=[]; traces=[]
    baseline=None
    modes=("dense","length-curriculum","shared-lora","split-lora") if a.extensions else BASE
    teacher=None
    if a.teacher_response:
        teacher=frozen_teacher(ref,len(vocab))
        modes=("kd","response-kd")
    for mode in modes:
        torch.manual_seed(481605)
        net=Net(len(vocab),mode).to(device)
        if mode in ("shared-lora","split-lora"):
            miss,extra=net.load_state_dict(baseline,strict=False)
            assert not extra and all(x.startswith("adapters.") for x in miss)
            net.requires_grad_(False)
            net.adapters.requires_grad_(True)
        adam=torch.optim.AdamW((t for t in net.parameters() if t.requires_grad),lr=3e-4,fused=True)
        torch.cuda.synchronize()
        st=perf_counter()
        net.train()
        course=sorted(batches,key=lambda items:max(len(train[j][0]) for j in items)) if mode=="length-curriculum" else batches
        for idx in course:
            x,y,p,s=encode([train[j] for j in idx])
            adam.zero_grad(set_to_none=True)
            with torch.autocast("cuda",torch.bfloat16):
                logits=net(x,p,s)
                if mode=="sequence-weight":
                    losses=F.cross_entropy(logits.transpose(1,2),y,reduction="none",ignore_index=-100)
                    loss=(losses.sum(dim=-1)/(y!=-100).sum(dim=-1)).mean()
                else:
                    loss=F.cross_entropy(logits.flatten(0,1),y.flatten(),ignore_index=-100)
                if teacher:
                    keep=y!=-100
                    with torch.no_grad():
                        old=teacher(x,p,s)
                        targets=None
                        if mode=="response-kd":
                            targets=(teacher(x,p+.25,s)-old,teacher(x,p,(s+1)%7)-old)
                    distill=F.kl_div(F.log_softmax(logits[keep].float()/1.5,dim=-1),
                                     F.softmax(old[keep].float()/1.5,dim=-1),reduction="batchmean")*2.25
                    loss=.5*(loss+distill)
                    if targets is not None:
                        delta=(net(x,p+.25,s)-logits,net(x,p,(s+1)%7)-logits)
                        loss=loss+.04*sum(F.mse_loss(centered(z)[keep],centered(t)[keep]) for z,t in zip(delta,targets))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
            adam.step()
        torch.cuda.synchronize()
        train_wall=perf_counter()-st
        if mode=="dense" and a.extensions:
            baseline={k:v.detach().clone() for k,v in net.state_dict().items()}
        net.eval()
        tested=0; nll=0.
        response_errors=[0.,0.]
        with torch.inference_mode():
            for i in range(0,len(val),8):
                x,y,p,s=encode(val[i:i+8])
                logits=net(x,p,s)
                nll+=float(F.cross_entropy(logits.flatten(0,1),y.flatten(),ignore_index=-100,reduction="sum"))
                tested+=int((y!=-100).sum())
                if teacher:
                    old=teacher(x,p,s)
                    keep=y!=-100
                    for idx,(q,r) in enumerate(((p+.25,s),(p,(s+1)%7))):
                        u=centered(teacher(x,q,r)-old)[keep]
                        v=centered(net(x,q,r)-logits)[keep]
                        response_errors[idx]+=float((u-v).square().mean(dim=-1).sum())
        st=perf_counter()
        m=[]
        for i,r in enumerate(roster[:4]):
            for j in range(2):
                text,native,terminal=generate(net,r,481670+i*23+j)
                m.append(dict(mode=mode,target=r["structure_group"],trial=j,native=native,terminal=terminal,slices=text))
        torch.cuda.synchronize()
        results.append(dict(mode=mode,parameters=sum(v.numel() for v in net.parameters()),
            gradient_parameters=sum(v.numel() for v in net.parameters() if v.requires_grad),train_wall_s=train_wall,
            tested_tokens=tested,val_token_nll=nll/tested,generated=len(m),native=sum(x["native"] for x in m),
            generation_s=perf_counter()-st,response_energy_MSE=response_errors[0]/tested if teacher else None,
            response_symmetry_MSE=response_errors[1]/tested if teacher else None))
        traces+=m
        names="096_response_kd.csv" if teacher else "095-097_extensions.csv" if a.extensions else "076-080-098_architecture_metrics.csv"
        csv_write(a.out/names,results)
        (a.out/"generations.json").write_text(json.dumps(traces,indent=2)+"\n")
        print(results[-1],flush=True)
    (a.out/"scope.json").write_text(json.dumps(dict(train_rows=len(train),validation_rows=len(val),steps=a.steps,
        seed=481605,scope="mechanism pilots, not canonical implementations or large scale model comparisons",
        limitation="full-history recomputation during pilot generation, no recurrent-cache or P96 throughput claim",
        identities={key:sha256((db/(key+".csv")).read_bytes()).hexdigest() for key in ("train","val")}),indent=2)+"\n")


if __name__=="__main__":
    main()
