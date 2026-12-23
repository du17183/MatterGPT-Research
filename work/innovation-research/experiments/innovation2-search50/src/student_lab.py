"""Paired compact Transformer training and real C2 generation for candidates 12 and 13."""
import copy
import csv
from collections import Counter
from hashlib import sha256
import json
from math import gcd
from time import perf_counter

from ase.data import atomic_numbers
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F


class CompactTransformer(nn.Module):
    def __init__(self,vocab,width=384,depth=6):
        super().__init__()
        self.words=nn.Embedding(vocab,width)
        self.pos=nn.Parameter(torch.empty(415,width))
        self.mark=nn.Parameter(torch.empty(2,width))
        self.prop=nn.Linear(1,width)
        self.sym=nn.Linear(7,width)
        self.blocks=nn.ModuleList([
            nn.TransformerEncoderLayer(width,6,4*width,dropout=0.,activation="gelu",
                                       batch_first=True,norm_first=True) for _ in range(depth)])
        self.norm=nn.LayerNorm(width)
        self.head=nn.Linear(width,vocab,bias=False)
        nn.init.normal_(self.pos,std=.02)
        nn.init.normal_(self.mark,std=.02)
        nn.init.normal_(self.words.weight,std=.02)

    def forward(self, ids, prop, sym):
        x=self.words(ids)+self.pos[:ids.size(1)]
        x=torch.cat(((self.prop(prop)+self.mark[0])[:,None],(self.sym(sym)+self.mark[1])[:,None],x),dim=1)
        length=x.size(1)
        mask=torch.ones((length,length),device=x.device,dtype=torch.bool).triu(1)
        for block in self.blocks:
            x=block(x,src_mask=mask,is_causal=True)
        return self.head(self.norm(x[:,2:]))


def composition(raw):
    counts=Counter(t for t in raw if t in atomic_numbers)
    div=gcd(*counts.values())
    return tuple(sorted((key,val//div) for key,val in counts.items())) if div else ()


def run(teacher,device,reference,g01,roster,systems,grammar,masker,Prefix,filtered,draw,output,seed,sync,steps,eval_count=4):
    assert device.type=="cuda"
    bos,eos=grammar.stoi[">"],grammar.stoi["<"]
    train=reference/"recovery_assets/restored/data/splits/train.csv"
    val=reference/"recovery_assets/restored/data/splits/val.csv"
    protected={}
    for name in ("D_dev","D_cal","D_reserve"):
        path=g01/"datasets"/(name+".local.json")
        if path.is_file():
            for t in json.loads(path.read_bytes()):
                first=next(i for i,q in enumerate(t["raw"].split()) if q.isdecimal())
                protected[composition(t["raw"].split()[:first])]=name
    rng=np.random.default_rng(seed)
    excluded=set(protected)
    max_tokens=192
    def read(src,forbidden):
        out=[]
        with src.open() as f:
            for row in csv.DictReader(f):
                tokens=row["SLICES"].split()
                if not tokens or len(tokens)+1>max_tokens or any(t not in grammar.stoi for t in tokens):
                    continue
                first=next((i for i,t in enumerate(tokens) if t.isdecimal()),len(tokens))
                formula=composition(tokens[:first])
                if formula in forbidden or not formula:
                    continue
                material=[bos]+[grammar.stoi[t] for t in tokens]+[eos]
                out.append((material,float(row["formation_energy_per_atom"]),systems.index(row["crystal_system"]),formula))
        return sorted(out,key=lambda row:len(row[0]))
    training=read(train,excluded)
    validation=read(val,{r[3] for r in training})
    assert len(training)>256 and len(validation)>=16
    valid_index=rng.choice(len(validation),size=min(len(validation),96),replace=False)
    validation=sorted([validation[i] for i in valid_index],key=lambda r:len(r[0]))
    eye=torch.eye(7,device=device)
    def make_batch(rows):
        b=len(rows)
        m=max(len(r[0]) for r in rows)-1
        x=np.full((b,m),eos,np.int64)
        y=np.full((b,m),-100,np.int64)
        for i,(seq,en,sy,_) in enumerate(rows):
            x[i,:len(seq)-1]=seq[:-1]
            y[i,:len(seq)-1]=seq[1:]
        return (torch.as_tensor(x,device=device),torch.as_tensor(y,device=device),
                torch.tensor([[r[1]] for r in rows],device=device,dtype=torch.float32),
                eye[[r[2] for r in rows]])
    torch.manual_seed(seed)
    template=CompactTransformer(len(grammar.stoi)).to(device)
    students={k:copy.deepcopy(template) for k in ("MLE","KD","KD_then_response")}
    del template
    optimizers={k:torch.optim.AdamW(m.parameters(),lr=3e-4,fused=True) for k,m in students.items()}
    latency={k:0. for k in students}
    lr=3e-4
    receipts=[]
    output.mkdir(parents=True,exist_ok=True)
    freeze=steps//2
    for step in range(steps):
        lo=int(rng.integers(len(training)-64))
        ii=rng.choice(64,size=12,replace=False)+lo
        x,y,p,s=make_batch([training[i] for i in ii])
        valid=y!=-100
        active_response=(step>=freeze and step%2==0)
        with torch.no_grad(), torch.autocast("cuda",torch.bfloat16):
            true=teacher(x,prop=p,sym=s)[0].float()
            p1=p+torch.full_like(p,.25)
            other=teacher(x,prop=p1,sym=s)[0].float() if active_response else None
        for name,net in students.items():
            optimizers[name].zero_grad(set_to_none=True)
            for group in optimizers[name].param_groups:
                group["lr"]=lr*min(1.,(step+1)/12)*max(.3,1-.7*step/steps)
            sync()
            t=perf_counter()
            with torch.autocast("cuda",torch.bfloat16):
                logits=net(x,p,s).float()
                ce=F.cross_entropy(logits.reshape(-1,logits.shape[-1]),y.ravel(),ignore_index=-100)
                loss=ce
                if name!="MLE":
                    kd=F.kl_div(F.log_softmax(logits[valid]/1.25,dim=-1),
                                F.softmax(true[valid]/1.25,dim=-1),reduction="batchmean")*1.25**2
                    loss=.45*ce+.55*kd
                if name=="KD_then_response" and active_response:
                    pred=net(x,p1,s).float()-logits
                    target=other-true
                    response=F.mse_loss((pred-pred.mean(-1,keepdim=True))[valid],
                                        (target-target.mean(-1,keepdim=True))[valid])
                    loss=loss+.45*response
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
            optimizers[name].step()
            sync()
            latency[name]+=perf_counter()-t
            if step%20==0 or step==steps-1:
                receipts.append(dict(step=step,arm=name,ce=float(ce.detach()),objective=float(loss.detach()),
                                     tokens=int(valid.sum()),train_seconds=latency[name]))
        if step%20==0:
            print(step,latency,flush=True)
    evaluated={**students,"Teacher":teacher}
    metrics=[]
    for label,net in evaluated.items():
        net.eval()
        nll=0.
        same=0
        seen=0
        local=0.
        parity=[]
        nparam=sum(x.numel() for x in net.parameters())
        with torch.inference_mode():
            for i in range(0,len(validation),12):
                x,y,p,s=make_batch(validation[i:i+12])
                valid=y!=-100
                target=teacher(x,prop=p,sym=s)[0]
                sync()
                t=perf_counter()
                scores=net(x,p,s) if label!="Teacher" else teacher(x,prop=p,sym=s)[0]
                sync()
                local+=perf_counter()-t
                seen+=int(valid.sum())
                nll+=float(F.cross_entropy(scores.reshape(-1,scores.size(-1)),y.ravel(),
                                          reduction="sum",ignore_index=-100))
                same+=int((scores.argmax(-1)[valid]==target.argmax(-1)[valid]).sum())
                z=net(x,p+.25,s) if label!="Teacher" else teacher(x,prop=p+.25,sym=s)[0]
                ref=teacher(x,prop=p+.25,sym=s)[0]-target
                dd=z-scores
                parity.append(float(F.mse_loss((dd-dd.mean(-1,keepdim=True))[valid],
                                              (ref-ref.mean(-1,keepdim=True))[valid])))
        metrics.append(dict(arm=label,nparam=nparam,val_tokens=seen,val_nll=nll/seen,teacher_top1=same/seen,
                            conditional_response_mse=float(np.mean(parity)),batch_forward_wall_s=local,
                            train_wall_s=latency.get(label),generated_cases=0,native=0,gen_wall_s=0.))
        if label!="Teacher":
            torch.save(dict(width=384,steps=steps,training_seed=seed,model=net.state_dict()),output/f"{label}.pt")
        print(metrics[-1],flush=True)

    @torch.inference_mode()
    def generate(target,label,net,stream_seed,n=4):
        tape=np.random.default_rng(stream_seed).random((n,416))
        context=target["raw"].split()
        j=next(i for i,t in enumerate(context) if t.isdecimal())
        words=context[:j]+["0"]
        prefixes=[Prefix(grammar) for _ in range(n)]
        for state in prefixes:
            for token in words:
                state.append(token)
        token_ids=[bos]+[grammar.stoi[t] for t in words]
        seqs=[list(token_ids) for _ in prefixes]
        ends=["LIMIT"]*n
        e=target["property"]
        s=eye[[systems.index(target["phase"])]]
        active=list(range(n))
        p=torch.tensor([[e]],device=device,dtype=torch.float32)
        sync()
        t=perf_counter()
        for length in range(len(token_ids),416):
            if not active:
                break
            ids=torch.tensor([seqs[i] for i in active],device=device)
            p_now,s_now=p.expand(len(active),1),s.expand(len(active),-1)
            output=net(ids,p_now,s_now) if label!="Teacher" else teacher(ids,prop=p_now,sym=s_now)[0]
            logits=output[:,-1,:]
            gates=[]; options=[]
            for idx in active:
                legal=masker.allowed_ids(prefixes[idx],416-length)
                options.append(legal)
                m=np.zeros(scores.shape[-1],dtype=bool)
                m[list(legal) if legal else [eos]]=True
                gates.append(m)
            masked=(logits/.9).masked_fill(~torch.as_tensor(np.asarray(gates),device=device),-torch.inf)
            p_next=torch.softmax(filtered(masked,50,.9),dim=-1)
            result=draw(p_next,torch.as_tensor(tape[active,length-1],device=device,dtype=torch.float64)).tolist()
            pending=[]
            for idx,token,valid in zip(active,result,options,strict=True):
                if not valid:
                    ends[idx]="DEAD_END"
                elif token==eos:
                    ends[idx]="EOS"
                else:
                    assert token in valid
                    prefixes[idx].append(grammar.itos[token])
                    seqs[idx].append(token)
                    pending.append(idx)
            active=pending
        sync()
        wall=perf_counter()-t
        return [dict(target=target["structure_group"],label=label,id=i,terminal=ends[i],
                     native=bool(grammar.native(" ".join(grammar.itos[t] for t in seq[1:]))) if ends[i]=="EOS" else False,
                     slices=" ".join(grammar.itos[t] for t in seq[1:])) for i,seq in enumerate(seqs)],wall
    requests=[]
    for row in metrics:
        name=row["arm"]
        for j,target in enumerate(list(roster.values())[:eval_count]):
            result,wall=generate(target,name,evaluated[name],seed+30271+j)
            row["generated_cases"]+=len(result)
            row["native"]+=sum(x["native"] for x in result)
            row["gen_wall_s"]+=wall
            requests.extend(result)
    for file,rows in (("student_metrics.csv",metrics),("training.csv",receipts)):
        with (output/file).open("w") as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    (output/"generation.json").write_text(json.dumps(requests,indent=2)+"\n")
    (output/"scope.json").write_text(json.dumps(dict(steps=steps,seed=seed,train_rows=len(training),
       protected_compositions=len(protected),train_sha256=sha256(train.read_bytes()).hexdigest(),
       val_sha256=sha256(val.read_bytes()).hexdigest(),test_rows=len(validation),
       contract="pilot only; development C2 parse and strict-composition validation (no P96 or D4 on pilot students)"),indent=2)+"\n")
