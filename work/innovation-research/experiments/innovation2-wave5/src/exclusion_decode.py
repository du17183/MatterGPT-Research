"""Pool decoding with exact finite exclusions and budgeted graph witnesses."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter
import sys

import numpy as np
import torch
from torch.nn import functional as F

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"innovation2-wave3/src"))
from action_residual import OnlineGraph, PHASE, SYSTEMS, WIDTH, model_env
from paired_decode import Packed
from residual_trie import Node, graph_key, variants

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"innovation2-wave4/src"))
from coupled_sampling import builder


class Decoder:
    def __init__(self, env):
        self.env = env
        self.model, self.hidden, self.g, Masks, self.Prefix, self.filtered, self.draw, _ = env
        self.mask = Masks(self.g)
        self.v = self.g.stoi
        self.eos = self.v["<"]
        self.cache = {}
        self.adapters={}
        self.stats = Counter()

    def setup(self, target, b):
        words=target["raw"].split()
        n=next(i for i,w in enumerate(words) if w.isdecimal())
        prompt=[self.v[">"]]+[self.v[w] for w in words[:n]]+[self.v["0"]]
        p=torch.tensor([[target["property"]]]*b,device="cuda",dtype=torch.float32)
        s=F.one_hot(torch.tensor([SYSTEMS.index(target["phase"])]*b,device="cuda"),7).float()
        return prompt,p,s

    def row(self, tokens, seed, draw_index, target, tape, stop, attempts):
        raw=" ".join(self.g.itos[t] for t in tokens[1:])
        return dict(draw=draw_index, seed=self.base_seed, request_id=f"{target['structure_group']}-{draw_index}",
            target_id=target["structure_group"],target_composition=target.get("composition",""),
            condition={"formation_energy_per_atom":target["property"]},reconstruction_seed=seed+draw_index,
            sampling_seed=seed,tape_sha=sha256(tape.astype("<f8").tobytes()).hexdigest(),status=stop,
            slices=raw,forward=attempts,tokens=len(tokens)-1,native_parse=bool(stop=="EOS" and self.g.native(raw)))

    @torch.inference_mode()
    def generate(self,target,batch,seed, sampler="iid", trie=None, tapes=None, capacity=None, guide=None):
        capacity=capacity or batch
        prompt,p,s=self.setup(target,capacity)
        if tapes is None:
            tapes=np.random.default_rng(seed).random((batch,416))
        u=torch.tensor(tapes,device="cuda",dtype=torch.float64)
        if capacity not in self.cache:
            self.cache[capacity]=Packed(self.model,capacity,"packed")
        cache=self.cache[capacity]
        cache.prefill(p,s)
        self.hidden.clear()
        states=[self.Prefix(self.g) for _ in range(batch)]
        graphs=[OnlineGraph(len(self.g.indices)) for _ in range(batch)] if sampler!="iid" or guide else None
        histories=[prompt.copy() for _ in range(batch)]
        traces=[[] for _ in range(batch)]
        cursor=[trie for _ in range(batch)]
        use_trie=trie is not None and trie.blocked>0.
        attempts=[0]*batch
        stops=["LENGTH_LIMIT"]*batch
        for position,t in enumerate(prompt):
            z=cache.step(position,torch.full((capacity,1),t,dtype=torch.long,device="cuda"))
            h=self.hidden.pop()
            if position:
                for k,state in enumerate(states):
                    if graphs is not None:
                        graphs[k].append(state,self.g.itos[t])
                    else:
                        state.append(self.g.itos[t])
        c=builder(sampler,seed,tapes,self.g,self.model) if sampler!="iid" else None
        active=list(range(batch))
        for j in range(len(prompt),416):
            ll=[self.mask.allowed_ids(states[k],416-j) for k in active]
            legal=np.zeros((len(active),len(self.v)),dtype=np.bool_)
            for i,allowed in enumerate(ll):
                legal[i,list(allowed) or [self.eos]]=True
            logits=z[active,0].masked_fill(~torch.as_tensor(legal,device="cuda"),-torch.inf)
            base=torch.softmax(self.filtered(logits/.9,50,.9),dim=-1)
            exact=base.double()
            exact=exact/exact.sum(-1,keepdim=True)
            if use_trie and any(cursor[i] is not None for i in active):
                factors=np.ones((len(active),len(self.v)),dtype=np.float64)
                for i,physical in enumerate(active):
                    if cursor[physical] is not None:
                        for token,factor in cursor[physical].factors().items():
                            factors[i,token]=factor
                adjusted=base.double()*torch.as_tensor(factors,device="cuda")
                mass=adjusted.sum(-1)
                exhausted=(mass<=1e-12).tolist()
                if any(exhausted):
                    self.stats["numeric_exhaustion"]+=sum(exhausted)
                    adjusted=torch.where((mass<=1e-12)[:,None],exact,adjusted)
            else:
                adjusted=base
                exhausted=[False]*len(active)
            if guide:
                cap=max(1,max(map(len,ll)))
                legal_ids=[]
                features=[]
                for k,allowed in zip(active,ll,strict=True):
                    if states[k].phase in PHASE and allowed:
                        feature=graphs[k].features(states[k],[self.g.itos[t] for t in allowed])
                    else:
                        feature=[(0,)*WIDTH]*len(allowed)
                    features.append(feature+[(0,)*WIDTH]*(cap-len(allowed)))
                    legal_ids.append(list(allowed)+[-1]*(cap-len(allowed)))
                ids=torch.tensor(legal_ids,device="cuda")
                f=torch.tensor(np.asarray(features,dtype=np.float32),device="cuda")
                delta=self.adapters[guide].guide(h[active,0],ids,f,guide)
                index=torch.where(ids<0,len(self.v),ids)
                weight=F.pad(torch.zeros_like(adjusted),(0,1)).scatter(1,index,delta)[:,:len(self.v)]
                adjusted=adjusted*weight.exp()
            if c is None:
                picked=self.draw(adjusted,u[active,j-1])
            else:
                picked=c.sample(adjusted,active,states,graphs,histories,ll,j-1,self.draw)
            # A single copy carries both the token and the base probability.
            receipts=torch.stack((picked.to(torch.float64),exact.gather(1,picked[:,None])[:,0]),dim=-1).tolist()
            proposed=[self.eos]*capacity
            following=[]
            for i,(k,(token,probability)) in enumerate(zip(active,receipts,strict=True)):
                token=int(token)
                attempts[k]+=1
                if exhausted[i]:
                    stops[k]="NUMERIC_EXHAUSTION"
                    continue
                if not ll[i]:
                    stops[k]="DEAD_END"
                    continue
                assert token in ll[i] and probability>0
                traces[k].append((token,probability))
                if use_trie and cursor[k] is not None:
                    cursor[k]=cursor[k].step(token)
                    assert cursor[k] is None or not cursor[k].terminal
                if token==self.eos:
                    stops[k]="EOS"
                    continue
                histories[k].append(token)
                if graphs is not None:
                    graphs[k].append(states[k],self.g.itos[token])
                else:
                    states[k].append(self.g.itos[token])
                proposed[k]=token
                following.append(k)
            active=following
            if not active or j==415:
                break
            z=cache.step(j,torch.as_tensor(proposed,device="cuda")[:,None])
            h=self.hidden.pop()
            self.stats["physical_slot_steps"]+=capacity
        self.stats["attempts"]+=batch
        self.stats["logical_token_forwards"]+=sum(attempts)
        rows=[self.row(t,seed,i,target,tapes[i],stops[i],attempts[i]) for i,t in enumerate(histories)]
        return rows,traces

    @torch.inference_mode()
    def replay_witnesses(self,target,prompt,words):
        if not words:
            return []
        b=len(words)
        _,p,s=self.setup(target,b)
        seqs=[[self.v[">"]]+[self.v[t] for t in row] for row in words]
        assert all(t[:len(prompt)] == prompt for t in seqs)
        assert len({len(t) for t in seqs})==1
        t=len(seqs[0])
        z=self.model(torch.tensor(seqs,device="cuda"),prop=p,sym=s)[0]
        self.hidden.clear()
        permitted=np.zeros((b,t-len(prompt)+1,len(self.v)),np.bool_)
        desired=[]
        for i,seq in enumerate(seqs):
            x=self.Prefix(self.g)
            for k,token in enumerate(seq[1:]+[self.eos],start=1):
                ll=self.mask.allowed_ids(x,416-k)
                if k>=len(prompt):
                    permitted[i,k-len(prompt),list(ll) or [self.eos]]=True
                x.append(self.g.itos[token])
            desired.append(seq[len(prompt):]+[self.eos])
        lv=z[:,len(prompt)-1:].reshape(-1,len(self.v))
        mask=torch.tensor(permitted.reshape(lv.shape),device="cuda")
        base=torch.softmax(self.filtered(lv.masked_fill(~mask,-torch.inf)/.9,50,.9),dim=-1).double()
        base=base/base.sum(-1,keepdim=True)
        ids=torch.tensor(desired,device="cuda")
        probs=base.gather(1,ids.reshape(-1,1)).reshape(b,-1).tolist()
        self.stats["witness_forwards"]+=b
        self.stats["witness_token_forwards"]+=b*t
        return [(d,p) for d,p in zip(desired,probs,strict=True) if all(x>0. for x in p)]

    def pool(self,target,batch,seed,mode,witness_limit):
        t0=perf_counter()
        self.stats.clear()
        before=Counter()
        if mode in ("iid","arithmetic-id","arithmetic-tour") or mode in self.adapters:
            kept,_=self.generate(target,batch,seed,mode if mode not in self.adapters else "iid",
                                 guide=mode if mode in self.adapters else None)
            raw=kept
        else:
            raw,paths=self.generate(target,batch,seed)
            kept=list(raw)
            valid_seen=set()
            leaves=Node()
            vacancies=[]
            witness_rows=[]
            method={"leaf":"token","graph":"edges","witness":"edges","axes":"axes","incidence":"incidence",
                    "incidence-reject":"incidence","leaf-reject":"token"}[mode]
            prompt,_,_=self.setup(target,1)
            rng=np.random.default_rng(seed+170339)
            def add(row,path):
                words=row["slices"].split()
                tag=graph_key(words,method)
                if path and path[-1][0]==self.eos:
                    leaves.insert(*zip(*path,strict=True))
                eligible=row["native_parse"] and tag not in valid_seen
                if eligible:
                    valid_seen.add(tag)
                    if mode=="witness":
                        witness_rows.append((words,tag))
                return eligible
            for i,(row,path) in enumerate(zip(raw,paths,strict=True)):
                # Retain original failure rows; renewal spends its bounded budget on matched duplicates.
                if row["native_parse"] and not add(row,path):
                    vacancies.append(i)
            self.stats["renewal_slots"]=len(vacancies)
            def add_witnesses():
                while witness_rows:
                    words,tag=witness_rows.pop()
                    candidates=[w for w in variants(words,witness_limit)
                                if [self.v[t] for t in w[:len(prompt)-1]]==prompt[1:]]
                    for seq,p in self.replay_witnesses(target,prompt,candidates):
                        assert graph_key(tuple(self.g.itos[t] for t in prompt[1:]+seq[:-1]),method)==tag
                        try:
                            self.stats["supported_witnesses"]+=leaves.insert(seq,p)
                        except ValueError as err:
                            if "probability drift" not in str(err):
                                raise
                            self.stats["witness_replay_drift"]+=1
            for i in vacancies:
                start=perf_counter()
                add_witnesses()
                # Same cap for all modes. Each failed renewal remains part of the compute ledger.
                for trial in range(2):
                    if self.stats["attempts"]>=2*batch:
                        break
                    if leaves.blocked>=1-1e-12:
                        break
                    tape=rng.random((1,416))
                    conditioning=None if mode.endswith("-reject") else leaves
                    rows,trace=self.generate(target,1,seed,trie=conditioning,tapes=tape,capacity=batch)
                    row=rows[0]
                    if add(row,trace[0]):
                        row.update(draw=i,request_id=raw[i]["request_id"],reconstruction_seed=seed+i,
                                   tape_sha=raw[i]["tape_sha"],selected_tape_sha=row["tape_sha"],
                                   renewed=True,renewal_trial=trial+1)
                        kept[i]=row
                        self.stats["renewal_accepted"]+=1
                        break
                before["renewal_wall_us"]+=int((perf_counter()-start)*1e6)
            before["excluded_prefix_mass"]=leaves.blocked
        end=perf_counter()
        d=dict(target=target["structure_group"],mode=mode,seed=seed,batch=batch,requests=batch,
            native=sum(x["native_parse"] for x in kept),wall_s=end-t0,start=t0,end=end,**self.stats,**before)
        return d,kept

def main():
    parser=ArgumentParser()
    for key in ("repo","ref","roster","out"):
        parser.add_argument(key,type=Path)
    parser.add_argument("--modes",nargs="+",default=("iid","arithmetic-id","arithmetic-tour","leaf","graph","witness","axes","incidence"))
    parser.add_argument("--seed",type=int,default=912030)
    parser.add_argument("--base-seed",type=int,default=9302)
    parser.add_argument("--batch",type=int,default=10)
    parser.add_argument("--targets",type=int,default=8)
    parser.add_argument("--witness-limit",type=int,default=3)
    parser.add_argument("--value-weights",type=Path)
    parser.add_argument("--batch-key")
    parser.add_argument("--request-suffix",default="")
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.fp32_precision="ieee"
    env=model_env(args.repo,args.ref,args.base_seed,incremental=True)
    decoder=Decoder(env)
    decoder.base_seed=args.base_seed
    if args.value_weights:
        from sibling_value import ARMS, ValueAdapter
        for mode in set(args.modes)&set(ARMS):
            head=ValueAdapter(len(env[2].stoi)).cuda().eval()
            leaf="siblings" if mode=="siblings-tight" else mode
            head.load_state_dict(torch.load(args.value_weights/f"{leaf}.pt",map_location="cpu",weights_only=True))
            decoder.adapters[mode]=head
    targets=json.loads(args.roster.read_bytes())[:args.targets]
    records=[]
    for i,target in enumerate(targets):
        for mode in args.modes[::1 if i%2==0 else -1]:
            batch=int(target[args.batch_key]) if args.batch_key else args.batch
            if not 1<=batch<=64:
                raise ValueError(f"Invalid batch quota for {target['structure_group']}")
            stats,rows=decoder.pool(target,batch,args.seed+i,mode,args.witness_limit)
            if args.request_suffix:
                for row in rows:
                    row["request_id"]+=args.request_suffix
            path=args.out/mode
            path.mkdir(exist_ok=True)
            (path/f"pool_{i:03d}.json").write_text(json.dumps(dict(metrics=stats,requests=rows),indent=2)+"\n")
            records.append(stats)
            print(json.dumps(stats),flush=True)
    (args.out/"results.json").write_text(json.dumps(dict(measurements=records,gpu=torch.cuda.get_device_name(),
          torch=torch.__version__,frozen_assets=env[-1],base_seed=args.base_seed),indent=2)+"\n")

if __name__=="__main__":
    main()
