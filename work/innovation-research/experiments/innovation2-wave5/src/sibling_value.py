"""Action-value adapters learned from matched rollout siblings."""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter
import sys

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"innovation2-wave3/src"))
from action_residual import OnlineGraph, PHASE, SYSTEMS, WIDTH, cmp, model_env

ARMS=("attribute","siblings","state-only","permuted","siblings-tight")


class ValueAdapter(nn.Module):
    def __init__(self, tokens):
        super().__init__()
        self.scale=nn.Parameter(torch.tensor([2,24,24,24,3,12,8,2,1,1,1,1],dtype=torch.float32),
                                requires_grad=False)
        self.context=nn.Sequential(nn.LayerNorm(512),nn.Linear(512,32),nn.Tanh())
        self.action=nn.Sequential(nn.Linear(WIDTH,32),nn.SiLU(),nn.Linear(32,32))
        self.embed=nn.Embedding(tokens,32)
        self.readout=nn.Linear(32,3)
        self.bias=nn.Linear(32,3)
        self.static=nn.Linear(32,3)

    def forward(self,h,ids,feature,state_only=False):
        shape=feature.shape
        context=self.context(h.float())
        z=self.action(feature.float()/self.scale)
        identity=self.embed(ids.clamp_min(0))
        if state_only:
            out=self.static(z)
        else:
            out=self.readout(context[:,None]*z + .4*identity)+self.bias(context)[:,None]
        return out.reshape(*shape[:2],3)

    def guide(self,h,ids,feature,mode):
        y=self.forward(h,ids,feature,mode=="state-only")
        score=y@torch.tensor([.40,.40,.20],device=y.device,dtype=y.dtype)
        if mode in ("siblings","siblings-tight","permuted"):
            limit=.30 if mode=="siblings-tight" else .65
            return (2.4*score).clamp(-limit,limit)
        return torch.log(.20+.80*score.sigmoid())


def sources(repo):
    for i in (1,2,3):
        yield repo/f"experiments/innovation2-wave2/raw/101-live-{i}-stream-d4-warm"
    w=repo/"experiments/innovation2-wave3/raw"
    for name in ("105-113-p96-frozen","103-confirm-p96-frozen","103-replication-p96-frozen"):
        yield w/name
    w=repo/"experiments/innovation2-wave4/raw"
    for name in ("153-pilot-p96-frozen","161-confirm-p96-frozen"):
        yield w/name


def read_pools(repo):
    seen=set()
    for source in sources(repo):
        for f in sorted(source.glob("pool_*/pools.json")):
            pool,=json.loads(f.read_bytes())
            names={x["id"]:x for x in pool["rows"]}
            ids={x["tape_sha"] for x in json.loads((f.parent/"queue.json").read_bytes())}
            if not ids or ids&seen:
                continue
            seen.update(ids)
            rows=json.loads((f.parent/"queue.json").read_bytes())
            counts=defaultdict(int)
            for row in names.values():
                if row["valid"]:
                    counts[row["e3"]]+=1
            values=[]
            for row in rows:
                v=names[row["request_id"]]
                valid=int(v["valid"])
                # Credit each observed E3 group once across its siblings.
                reward=[valid, int(v["joint"]), (1/counts[v["e3"]]) if valid else 0.]
                values.append((row["slices"].split(),row["status"],reward))
            first=next(iter(names.values()))
            yield pool["target_id"], first["target"], first["system"],values


def build(repo,env):
    model,hidden,g,Mask,Prefix,*_=env
    mask=Mask(g)
    v=g.stoi
    split={}
    example=[]
    counters=defaultdict(int)
    for target,prop,system,rows in read_pools(repo):
        composition=cmp(rows[0][0])
        fold="heldout" if int.from_bytes(sha256(repr(composition).encode()).digest()[:2],"little")%5==0 else "train"
        split[target]=fold
        q=defaultdict(lambda:defaultdict(list))
        for words,terminal,reward in rows:
            if not words or any(w not in v for w in words):
                continue
            boundary=next((i for i,w in enumerate(words) if w.isdecimal()),None)
            if boundary is None or boundary+1>=len(words):
                continue
            seq=([v[">"]]+[v[w] for w in words]+([v["<"]] if terminal=="EOS" else []))
            for k in range(boundary+2,min(len(seq),416)):
                q[tuple(seq[:k])][seq[k]].append(reward)
        for prefix,children in q.items():
            n=sum(map(len,children.values()))
            if len(children)<2:
                # A matched-prefix cohort supports a conditional action contrast.
                continue
            states=Prefix(g)
            graph=OnlineGraph(len(g.indices))
            for t in prefix[1:]:
                graph.append(states,g.itos[t])
            if states.phase not in PHASE:
                continue
            choices=sorted(children)
            if not set(choices)<=set(mask.allowed_ids(states,416-len(prefix))):
                counters["inconsistent_replay"]+=1
                continue
            f=graph.features(states,[g.itos[t] for t in choices])
            stats=np.stack([np.mean(children[t],axis=0) for t in choices])
            counts=[len(children[t]) for t in choices]
            example.append((fold,prefix,prop,SYSTEMS.index(system),choices,f,stats,counts,target))
            counters[fold]+=1
    assert set(split.values())=={"train","heldout"}
    assert counters["train"]>=30 and counters["heldout"]>=5,dict(counters)
    example.sort(key=lambda r:len(r[1]))
    cap=max(len(r[4]) for r in example)
    features=np.zeros((len(example),cap,WIDTH),dtype=np.float32)
    ids=np.full((len(example),cap),-1,dtype=np.int64)
    rewards=np.zeros((len(example),cap,3),dtype=np.float32)
    counts=np.zeros((len(example),cap),dtype=np.float32)
    for i,(_,_,_,_,choices,f,s,n,_) in enumerate(example):
        ids[i,:len(choices)]=choices
        features[i,:len(choices)]=f
        rewards[i,:len(choices)]=s
        counts[i,:len(choices)]=n
    xs=[]
    with torch.inference_mode():
        for start in range(0,len(example),18):
            bunch=example[start:start+18]
            lengths=[len(r[1]) for r in bunch]
            x=torch.tensor([(*r[1],*([v["<"]]*(max(lengths)-len(r[1])))) for r in bunch],device="cuda")
            prop=torch.tensor([[r[2]] for r in bunch],device="cuda",dtype=torch.float32)
            sym=F.one_hot(torch.tensor([r[3] for r in bunch],device="cuda"),7).float()
            model(x,prop=prop,sym=sym)
            h=hidden.pop()[range(len(bunch)),torch.tensor(lengths,device="cuda")-1]
            xs.append(h.clone().half())
    h=torch.cat(xs,dim=0).clone().to(torch.float32)
    d=(h,*(torch.tensor(x,device="cuda") for x in (ids,features,rewards,counts)))
    groups={f:torch.tensor([i for i,r in enumerate(example) if r[0]==f],device="cuda")
            for f in ("train","heldout")}
    return d,groups,dict(counters),split


def centered(x,w):
    return x-(x*w).sum(1,keepdim=True)/w.sum(1,keepdim=True)


def loss_of(pred,target,counts,mode):
    w=counts[...,None]
    if mode in ("attribute","state-only"):
        loss=F.binary_cross_entropy_with_logits(pred,target,reduction="none")
    else:
        if mode=="permuted":
            n=(counts>0).sum(dim=-1)[:,None]
            picks=(torch.arange(counts.shape[1],device=counts.device)[None,:]+1) % n
            target=target.gather(1,picks[...,None].expand_as(target))
        loss=(centered(pred,w)-centered(target,w)).square()
    return (loss*w).sum()/(3*w.sum())


def main():
    ap=ArgumentParser()
    for key in ("repo","ref","out"):
        ap.add_argument(key,type=Path)
    ap.add_argument("--frozen-seed",type=int,default=9301)
    ap.add_argument("--seed",type=int,default=820203)
    ap.add_argument("--steps",type=int,default=360)
    a=ap.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.fp32_precision="ieee"
    env=model_env(a.repo,a.ref,a.frozen_seed,incremental=True)
    d,groups,stats,split=build(a.repo,env)
    print(stats,flush=True)
    start=perf_counter()
    results={}
    for mode in ARMS[:-1]:
        torch.manual_seed(a.seed)
        net=ValueAdapter(len(env[2].stoi)).cuda()
        adam=torch.optim.AdamW(net.parameters(),lr=.001,weight_decay=.01)
        indices=groups["train"]
        for _ in range(a.steps):
            take=indices[torch.randint(len(indices),(96,),device="cuda")]
            h,i,f,r,n=(x[take] for x in d)
            pred=net(h,i,f,mode=="state-only")
            loss=loss_of(pred,r,n,mode)
            adam.zero_grad(set_to_none=True)
            loss.backward()
            adam.step()
        with torch.no_grad():
            h,i,f,r,n=(x[groups["heldout"]] for x in d)
            pred=net(h,i,f,mode=="state-only")
            p=pred.sigmoid() if mode in ("attribute","state-only") else pred
            w=n[...,None]
            denom=3*w.sum()
            predc=centered(p,w)
            targetc=centered(r,w)
            targetss=(targetc.square()*w).sum()/denom
            error=((predc-targetc).square()*w).sum()/denom
            alignment=(predc*targetc*w).sum()/denom
            results[mode]=dict(heldout_matched_rmse=float(error.sqrt()), zero_rmse=float(targetss.sqrt()),
                               alignment=float(alignment),points=len(i))
        torch.save(net.state_dict(),a.out/f"{mode}.pt")
        print(mode,results[mode],flush=True)
    (a.out/"metrics.json").write_text(json.dumps(dict(arms=results,labels=["valid","joint_proxy","E3_inverse_count"],
        fold_counts=stats,composition_groups=split,weights=env[-1],seconds=perf_counter()-start),indent=2)+"\n")


if __name__=="__main__":
    main()
