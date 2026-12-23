"""Learn an arithmetic-order score from causal graph progress in frozen rollouts."""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import sys
from time import perf_counter

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"innovation2-wave3/src"))
from action_residual import OnlineGraph, PHASE, SYSTEMS, WIDTH, cmp, model_env


class OrdinalHead(nn.Module):
    def __init__(self,vocab,state_only=False):
        super().__init__()
        self.state_only=state_only
        self.register_buffer("scale", torch.tensor([2,24,24,24,3,12,8,2,1,1,1,1],dtype=torch.float32))
        self.q=nn.Sequential(nn.LayerNorm(512),nn.Linear(512,32),nn.Tanh())
        self.a=nn.Sequential(nn.Linear(WIDTH,32),nn.SiLU(),nn.Linear(32,32))
        self.tok=nn.Embedding(vocab,32)
        self.out=nn.Linear(32,1)

    def forward(self,hidden,ids,features):
        a=self.a(features.float()/self.scale)
        if not self.state_only:
            a=a*(1+self.q(hidden.float())[:,None])+.35*self.tok(ids.clamp_min(0))
        return self.out(a).squeeze(-1)


def rollouts(repo):
    sources=(
        "innovation2-wave3/raw/103-confirm-p96-frozen",
        "innovation2-wave3/raw/103-replication-p96-frozen",
        "innovation2-wave4/raw/161-confirm-p96-frozen",
        "innovation2-wave4/raw/153-pilot-p96-frozen",
        "innovation2-wave5/raw/208-independent-p96-iid",
        "innovation2-wave5/raw/220-p96-iid",
        "innovation2-wave6/raw/253-pilot-p96",
    )
    for source in sources:
        for queue in sorted((repo/"experiments"/source).glob("pool_*/queue.json")):
            e=queue.parent/"evaluation/work/endpoint_records.json"
            if not e.is_file():
                continue
            meta={r["request_id"]:r for r in json.loads(e.read_bytes())}
            for row in json.loads(queue.read_bytes()):
                if row["native_parse"] and row["status"]=="EOS":
                    yield row,meta[row["request_id"]]["target_system"]


def training_points(words, grammar, State, rng):
    state=State(grammar)
    graph=OnlineGraph(len(grammar.indices))
    track=[]
    marked=[]
    for j,w in enumerate(words):
        if state.phase in PHASE and j>0:
            f,=graph.features(state,[w])
            marked.append((j,grammar.stoi[w],f))
        track.append((len(graph.seen),state.coverage_bits.bit_count(),graph.rank,graph.joins))
        graph.append(state,w)
    track.append((len(graph.seen),state.coverage_bits.bit_count(),graph.rank,graph.joins))
    n=max(1,state.n)
    result=[]
    for j,token,feature in rng.sample(marked,min(22,len(marked))):
        a=np.asarray(track[j]); b=np.asarray(track[min(len(words),j+12)])
        gain=float((b-a)@np.array([.45/4,.24/n,.16/3,.15/n]))
        result.append((j,token,feature,gain))
    return result


def main():
    p=ArgumentParser()
    for name in ("repo","ref","out"):
        p.add_argument(name,type=Path)
    p.add_argument("--exclude",type=Path,nargs="+",required=True)
    p.add_argument("--base-seed",type=int,default=9302)
    p.add_argument("--training-seed",type=int,default=971317)
    p.add_argument("--steps",type=int,default=520)
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.fp32_precision="ieee"
    env=model_env(args.repo,args.ref,args.base_seed,incremental=True)
    model,hidden,g,_,State,*_=env
    excluded={cmp(r["raw"].split()) for f in args.exclude for r in json.loads(f.read_bytes())}
    records=[]
    seen=set()
    rng=Random(args.training_seed)
    for r,system in rollouts(args.repo):
        words=r["slices"].split()
        c=cmp(words)
        if c in excluded or not (18<=len(words)<=414) or not set(words)<=g.stoi.keys():
            continue
        key=(r["slices"], r["condition"]["formation_energy_per_atom"],system)
        if key in seen:continue
        seen.add(key)
        points=training_points(words,g,State,rng)
        if not points:continue
        fold="heldout" if int(sha256(repr(c).encode()).hexdigest()[:7],16)%5==0 else "train"
        records.append((words,r["condition"]["formation_energy_per_atom"],SYSTEMS.index(system),points,fold))
    assert len(records)>=100
    records.sort(key=lambda x:len(x[0]))
    dataset=defaultdict(list)
    start=perf_counter()
    with torch.inference_mode():
        for i in range(0,len(records),12):
            batch=records[i:i+12]
            n=max(len(r[0]) for r in batch)+1
            ids=torch.tensor([([g.stoi[">"]]+[g.stoi[w] for w in r[0]]+[g.stoi["<"]]*(n-len(r[0])-1))
                              for r in batch],device="cuda")
            p=torch.tensor([[row[1]] for row in batch],device="cuda",dtype=torch.float32)
            s=F.one_hot(torch.tensor([row[2] for row in batch],device="cuda"),7).float()
            model(ids,prop=p,sym=s)
            h=hidden.pop()
            for k,(_,_,_,points,fold) in enumerate(batch):
                step,act,f,z=zip(*points,strict=True)
                for j,token,feature,y in zip(step,act,f,z,strict=True):
                    dataset[fold].append((h[k,j].cpu().half().numpy(),token,feature,y))
    data={}
    for k,v in dataset.items():
        h,t,f,y=zip(*v,strict=True)
        data[k]=(torch.tensor(np.stack(h),device="cuda",dtype=torch.float32),
                 torch.tensor(t,device="cuda")[:,None],torch.tensor(f,device="cuda")[:,None],
                 torch.tensor(y,device="cuda",dtype=torch.float32))
    result={}
    for arm in ("state","hidden"):
        torch.manual_seed(args.training_seed)
        head=OrdinalHead(len(g.stoi),state_only=arm=="state").cuda()
        opt=torch.optim.AdamW(head.parameters(),lr=.00065,weight_decay=.03)
        h,t,f,y=data["train"]
        for _ in range(args.steps):
            j=torch.randint(len(y),(128,),device="cuda")
            pred=head(h[j],t[j],f[j])[:,0]
            loss=(pred-y[j]).square().mean()
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()
        with torch.no_grad():
            hv,tv,fv,yv=data["heldout"]
            pred=head(hv,tv,fv)[:,0]
            rmse=float((pred-yv).square().mean().sqrt())
            mean_rmse=float((y.mean()-yv).square().mean().sqrt())
            result[arm]=dict(rmse=rmse,mean_rmse=mean_rmse,heldout=len(yv),training=len(y))
        torch.save(head.state_dict(),args.out/f"{arm}.pt")
        print(arm,result[arm],flush=True)
    (args.out/"metrics.json").write_text(json.dumps(dict(rollouts=len(records),arms=result,elapsed=perf_counter()-start,
       label="next-four-event graph progress",frozen=env[-1]),indent=2)+"\n")


if __name__=="__main__":
    main()
