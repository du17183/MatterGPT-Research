"""Learn a diminishing discovery curve from frozen Transformer prompt features."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from itertools import combinations
import json
from math import comb
from pathlib import Path
from random import Random
import sys

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"innovation2-wave3/src"))
from action_residual import SYSTEMS,cmp,model_env


def pools(repo):
    paths=(
        "innovation2-wave3/raw/103-confirm-p96-frozen",
        "innovation2-wave3/raw/103-replication-p96-frozen",
        "innovation2-wave4/raw/161-confirm-p96-frozen",
        "innovation2-wave4/raw/153-pilot-p96-frozen",
        "innovation2-wave5/raw/208-independent-p96-iid",
        "innovation2-wave5/raw/220-p96-iid",
    )
    for key in paths:
        for p in sorted((repo/"experiments"/key).glob("pool_*/pools.json")):
            d,=json.loads(p.read_bytes())
            r=json.loads((p.parent/"queue.json").read_bytes())[0]
            a=d["rows"][0]
            if len(d["rows"])>=8:
                yield d["target_id"],r["slices"],a["target"],a["system"],d["rows"]


def descriptors(example):
    active=[x for x in example if x["valid"]]
    c=Counter(x["e3"] for x in active)
    clusters=len({x.get("cluster") for x in active if x.get("cluster") is not None})
    return [len(active)/4,len(c)/4,clusters/4,
            sum(x==1 for x in c.values())/4,sum(x==2 for x in c.values())/2,
            sum(r["joint"] for r in example)/4]


def unseen_curve(observed,remainder):
    hidden=Counter(x["e3"] for x in remainder if x["valid"] and x["e3"] not in observed)
    n=len(remainder)
    def cdf(k):
        return sum(1-(comb(n-m,k)/comb(n,k) if n-m>=k else 0.) for m in hidden.values())
    a=np.array([cdf(k) for k in range(5)])
    return np.diff(a)


def prompt(words,vocab):
    i=next(k for k,w in enumerate(words) if w.isdecimal())
    return [vocab[">"]]+[vocab[w] for w in words[:i]]+[vocab["0"]]


@torch.inference_mode()
def embed(model,capture,g,rows):
    x=[prompt(q[0].split(),g.stoi) for q in rows]
    n=[len(t) for t in x]
    ids=torch.tensor([s+[g.stoi["<"]]*(max(n)-len(s)) for s in x],device="cuda")
    prop=torch.tensor([[q[1]] for q in rows],device="cuda",dtype=torch.float32)
    cls=torch.tensor([SYSTEMS.index(q[2]) for q in rows],device="cuda")
    model(ids,prop=prop,sym=F.one_hot(cls,7).float())
    h=capture.pop()[range(len(n)),torch.tensor(n,device="cuda")-1]
    return h.float().cpu().numpy()


class Curve(nn.Module):
    def __init__(self,with_hidden=True):
        super().__init__()
        self.with_hidden=with_hidden
        self.context=nn.Sequential(nn.LayerNorm(512),nn.Linear(512,12),nn.Tanh())
        self.rate=nn.Sequential(nn.Linear(18 if with_hidden else 6,16),nn.Tanh(),nn.Linear(16,2))

    def forward(self,h,f):
        x=torch.cat((f,self.context(h)),dim=-1) if self.with_hidden else f
        p,s=self.rate(x).sigmoid().unbind(-1)
        return p[:,None]*s[:,None]**torch.arange(4,device=h.device)[None]


def main():
    p=ArgumentParser()
    for name in ("repo","ref","roster","pilot","out"):
        p.add_argument(name,type=Path)
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.fp32_precision="ieee"
    model,capture,grammar,*_=model_env(args.repo,args.ref,9302,incremental=True)
    roster=json.loads(args.roster.read_bytes())
    forbidden={cmp(t["raw"].split()) for t in roster}
    history=[row for row in pools(args.repo) if cmp(row[1].split()) not in forbidden]
    assert len(history)>=40
    encoded=np.concatenate([embed(model,capture,grammar,[x[1:4] for x in history[i:i+12]])
                            for i in range(0,len(history),12)])
    rng=Random(262253)
    matrix=defaultdict(list)
    for i,(key,raw,_,_,rows) in enumerate(history):
        c=cmp(raw.split())
        fold="heldout" if int(sha256(repr(c).encode()).hexdigest()[:6],16)%5==0 else "train"
        indices=list(combinations(range(len(rows)),4))
        for picked in rng.sample(indices,min(32,len(indices))):
            a=[rows[k] for k in picked]
            b=[row for k,row in enumerate(rows) if k not in picked]
            selected={x["e3"] for x in a if x["valid"]}
            matrix[fold].append((encoded[i],descriptors(a),unseen_curve(selected,b)))
    arrays={}
    for k,x in matrix.items():
        arrays[k]=[torch.tensor(np.asarray(y),device="cuda",dtype=torch.float32) for y in zip(*x,strict=True)]
    metrics={}
    models={}
    for name,has_hidden in (("state",False),("transformer",True)):
        torch.manual_seed(262253)
        net=Curve(has_hidden).cuda()
        adam=torch.optim.AdamW(net.parameters(),lr=.002,weight_decay=.035)
        h,f,y=arrays["train"]
        for _ in range(340):
            i=torch.randint(len(h),(96,),device="cuda")
            z=net(h[i],f[i])
            loss=(z-y[i]).square().mean()
            adam.zero_grad(set_to_none=True)
            loss.backward()
            adam.step()
        with torch.no_grad():
            hh,ff,yy=arrays["heldout"]
            z=net(hh,ff)
            naive=ff[:,3:4].expand_as(yy)
            metrics[name]={"rmse":float((z-yy).square().mean().sqrt()),
                           "constant_GT_rmse":float((naive-yy).square().mean().sqrt())}
        torch.save(net.state_dict(),args.out/f"{name}.pt")
        models[name]=net.eval()
    (args.out/"metrics.json").write_text(json.dumps(dict(history=len(history),arm=metrics,
        heldout_rows=len(arrays["heldout"][0]),excluded_prospective_compositions=len(forbidden)),indent=2)+"\n")
    by={}
    for f in args.pilot.glob("pool_*/pools.json"):
        d,=json.loads(f.read_bytes());by[d["target_id"]]=d["rows"]
    for row in roster:
        if row["structure_group"] not in by:
            by[row["structure_group"]]=[]
    encoded=np.concatenate([embed(model,capture,grammar,[(t["raw"],t["property"],t["phase"]) for t in roster[i:i+12]])
                           for i in range(0,len(roster),12)])
    recipes={name:{} for name in models}
    for block in sorted({x["block"] for x in roster}):
        ids=[i for i,t in enumerate(roster) if t["block"]==block]
        features=torch.tensor([descriptors(by[roster[i]["structure_group"]]) for i in ids],device="cuda")
        code=torch.tensor(encoded[ids],device="cuda")
        with torch.no_grad():
            for name,net in models.items():
                marg=net(code,features).cpu().numpy()
                quota=[1]*len(ids)
                for _ in range(len(ids)):
                    pick=max(range(len(ids)),key=lambda i:(marg[i,quota[i]] if quota[i]<4 else -1,
                                                         -quota[i],-i))
                    quota[pick]+=1
                recipes[name].update({roster[i]["structure_group"]:n for i,n in zip(ids,quota,strict=True)})
    for m,recipe in recipes.items():
        rows=[dict(r,batch_quota=recipe[r["structure_group"]]) for r in roster]
        (args.out/f"253-roster-learned-{m}.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n")


if __name__=="__main__":
    main()
