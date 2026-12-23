"""Exact-prefix arithmetic sampling with phase and graph-conditioned token order."""
from argparse import ArgumentParser
from collections import defaultdict
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
import torch
from torch.nn import functional as F

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"innovation2-wave5/src"))
import exclusion_decode as decode
from coupled_sampling import Coupling, builder as original_builder


MODES=("arithmetic-graph","arithmetic-graph-reflect","arithmetic-role",
       "arithmetic-event-reset","arithmetic-event-graph","arithmetic-hidden","arithmetic-learned-state")


class AdaptiveArithmetic(Coupling):
    def __init__(self,mode,seed,tapes,grammar,head=None,hook=None):
        super().__init__(mode,seed,tapes,grammar)
        self.head=head
        self.hook=hook

    def ranked(self,k,state,graph,history,tokens):
        g=self.g.itos
        if not tokens:
            return ()
        if self.mode=="arithmetic-role":
            def key(token):
                word=g[token]
                if word=="<":
                    return (-1,0,0,token)
                if word.isdecimal():
                    i=int(word)
                    return (0,int(graph.degree[i]>0),abs(i-(state.u or 0)),i)
                return (1,sum(x!="o" for x in word),word,token)
            return sorted(tokens,key=key)
        features=graph.features(state,[g[t] for t in tokens])
        return [t for f,t in sorted(zip(features,tokens,strict=True),
                       key=lambda x:(x[0][7:],x[0][5:7],x[1]))]

    def sample(self,probabilities,active,states,graphs,histories,legal,position,original_draw):
        if self.code is None:
            ranks=np.random.default_rng(self.seed+295163).permutation(len(self.tapes))
            self.code=torch.as_tensor((ranks+self.tapes[0,position])/len(ranks),device="cuda",dtype=torch.float64)
        if self.mode in ("arithmetic-event-reset","arithmetic-event-graph"):
            by_prefix=defaultdict(list)
            for i in active:
                if states[i].phase=="edge":
                    by_prefix[tuple(histories[i])].append(i)
            rng=np.random.default_rng(np.random.SeedSequence([self.seed,position,448701]))
            reset_idx,reset_values=[],[]
            for ids in by_prefix.values():
                reset_idx.extend(ids)
                reset_values.extend((rng.permutation(len(ids))+rng.random())/len(ids))
            if reset_idx:
                self.code[reset_idx]=torch.tensor(reset_values,device="cuda",dtype=torch.float64)
        u=self.code[active]
        if self.mode=="arithmetic-graph-reflect":
            reflect=torch.tensor([(graphs[k].edges+states[k].u if states[k].u is not None else graphs[k].edges)%2
                                  for k in active],device="cuda",dtype=torch.bool)
            u=torch.where(reflect,1-u,u).clamp(0.,1-2**-53)
        V=probabilities.shape[-1]
        if self.mode in ("arithmetic-hidden","arithmetic-learned-state"):
            candidates=[list(x)+[-1]*(max(map(len,legal),default=0)-len(x)) for x in legal]
            cap=max(1,max(map(len,candidates),default=0))
            if cap==1:
                candidates=[x or [-1] for x in candidates]
            ids=torch.tensor(candidates,device="cuda")
            f=[]
            for i,possible in zip(active,legal,strict=True):
                feat=graphs[i].features(states[i],[self.g.itos[x] for x in possible]) if possible else []
                f.append(feat+[(0,)*12]*(cap-len(feat)))
            ff=torch.tensor(np.asarray(f,dtype=np.float32),device="cuda")
            h=self.hook[0]
            if h.ndim==3:
                h=h[:,0]
            score=self.head(h[active].float(),ids,ff)
            key=F.pad(torch.full_like(probabilities,1e3),(0,1))
            j=torch.where(ids>=0,ids,V)
            order=key.scatter(1,j,score)[:,:V].argsort(dim=1,stable=True)
        elif self.mode=="arithmetic-event-reset":
            order=None
        else:
            keys=[]
            for i,ll in zip(active,legal,strict=True):
                valid=self.ranked(i,states[i],graphs[i],histories[i],ll)
                present=set(valid)
                keys.append(list(valid)+[v for v in range(V) if v not in present])
            order=torch.tensor(keys,device="cuda")
        p=probabilities if order is None else probabilities.gather(1,order)
        cumulative=p.double().cumsum(-1)
        scaled=u[:,None]*cumulative[:,-1:]
        index=(cumulative<=scaled).sum(1).clamp_max(V-1)
        offset=torch.where(index==0,0.,cumulative.gather(1,(index-1).clamp_min(0)[:,None])[:,0])
        width=p.gather(1,index[:,None])[:,0].double()
        self.code[active]=((scaled[:,0]-offset)/width.clamp_min(1e-300)).clamp(0.,1-2**-53)
        self.calls+=len(active)
        return index if order is None else order.gather(1,index[:,None])[:,0]


def main():
    a=ArgumentParser()
    for name in ("repo","ref","roster","out"): a.add_argument(name,type=Path)
    a.add_argument("--base-seed",type=int,default=9302)
    a.add_argument("--seed",type=int,default=971303)
    a.add_argument("--targets",type=int,default=8)
    a.add_argument("--batch",type=int,default=8)
    a.add_argument("--modes",nargs="+",default=("iid","arithmetic-id","arithmetic-tour",*MODES[:-2]))
    a.add_argument("--weights",type=Path)
    args=a.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.fp32_precision="ieee"
    env=decode.model_env(args.repo,args.ref,args.base_seed,incremental=True)
    worker=decode.Decoder(env)
    worker.base_seed=args.base_seed
    heads={}
    hook=[None]
    if args.weights:
        from ordinal_head import OrdinalHead
        for m,arm in (("arithmetic-hidden","hidden"),("arithmetic-learned-state","state")):
            if m not in args.modes:
                continue
            head=OrdinalHead(len(env[2].stoi),state_only=arm=="state").cuda().eval()
            head.load_state_dict(torch.load(args.weights/f"{arm}.pt",weights_only=True,map_location="cpu"))
            heads[m]=head
        env[0].head.register_forward_pre_hook(lambda _,inputs: hook.__setitem__(0,inputs[0]))
    def make(mode,seed,tapes,grammar,model):
        if mode not in MODES:
            return original_builder(mode,seed,tapes,grammar,model)
        return AdaptiveArithmetic(mode,seed,tapes,grammar,heads.get(mode),hook)
    decode.builder=make
    rows=json.loads(args.roster.read_bytes())[:args.targets]
    output=[]
    for ix,row in enumerate(rows):
        for mode in args.modes[::1 if ix%2==0 else -1]:
            torch.cuda.synchronize()
            tick=perf_counter()
            worker.stats.clear()
            jobs,_=worker.generate(row,args.batch,args.seed+ix,mode)
            torch.cuda.synchronize()
            end=perf_counter()
            values=dict(target=row["structure_group"],mode=mode,requests=args.batch,start=tick,end=end,wall_s=end-tick,
                        seed=args.seed+ix,native=sum(x["native_parse"] for x in jobs),**worker.stats)
            d=args.out/mode
            d.mkdir(exist_ok=True)
            (d/f"pool_{ix:03d}.json").write_text(json.dumps(dict(metrics=values,requests=jobs),indent=2)+"\n")
            print(json.dumps(values),flush=True)
            output.append(values)
    (args.out/"results.json").write_text(json.dumps(dict(measurements=output,weights=env[-1],GPU=torch.cuda.get_device_name()),indent=2)+"\n")


if __name__=="__main__":
    main()
