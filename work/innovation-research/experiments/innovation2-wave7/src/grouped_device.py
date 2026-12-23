"""Decode different target conditions in one CUDA Graph at absolute token positions."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
import torch

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"innovation2-wave5/src"))
from device_graph import Decoder, DeviceLoop, model_env


class GroupedLoop(DeviceLoop):
    def __init__(self,decoder,pools,draws):
        super().__init__(decoder,pools*draws)
        self.pools=pools
        self.draws=draws
        self.atom_count=torch.ones(self.size,device="cuda",dtype=torch.long)
        self.prompt_end=torch.ones_like(self.atom_count)
        self.prompt=self.tokens.clone()

    def migrate(self,dest,groups,position):
        slots=torch.tensor([g*self.draws+i for g in groups for i in range(self.draws)],
                           device="cuda")
        for name in ("phase","atom_count","fst","snd","alive","failure","logits",
                     "uniforms","current","cover","prompt_end"):
            getattr(dest,name).copy_(getattr(self,name).index_select(0,slots))
        dest.count.copy_(self.count)
        dest.tokens.copy_(self.tokens.index_select(1,slots))
        dest.prompt.copy_(self.prompt.index_select(1,slots))
        for src,out in zip(self.kv.cache,dest.kv.cache,strict=True):
            out[...,:position+1,:].copy_(src[...,:position+1,:].index_select(2,slots))

    def legal_mask(self):
        n=self.atom_count
        endpoints=self.nodes[None,:]
        left=416-self.count
        unseen=(~self.cover).long()
        missing=n-self.cover.long().sum(-1)
        first=unseen.gather(1,self.fst[:,None])
        second=unseen.gather(1,self.snd[:,None])
        c0=3+self.lower(missing[:,None]-unseen-1)
        c1=2+self.lower(missing[:,None]-unseen-first*(endpoints!=self.fst[:,None]))
        c2=1+self.lower(missing-first[:,0]-second[:,0]*(self.fst!=self.snd))
        allow_endpoints=(endpoints<n[:,None])&((self.phase<2)[:,None])&(
            left>=torch.where((self.phase==1)[:,None],c1,c0))
        allow_image=(self.phase==2)&(left>=c2)
        self.mask_register.zero_()
        self.mask_register.index_copy_(1,self.index_ids,allow_endpoints)
        self.mask_register.index_copy_(1,self.images,allow_image[:,None].expand(-1,len(self.images)))
        self.mask_register[:,self.eos].copy_((self.phase==0)&(missing==0))
        return self.mask_register

    def step(self,cap):
        position=self.count.clamp_max(415)
        cache_pos=position.clamp_max(min(cap-2,414))
        within=self.count<416
        prefill=(self.count<self.prompt_end)&within&self.alive
        decode=self.alive&within&~prefill
        allow=self.legal_mask()
        possible=allow.any(1)
        allowed_now=decode&possible
        mask=allow&allowed_now[:,None]
        mask[:,self.eos].logical_or_(~allowed_now)
        z=(self.logits/.9).masked_fill(~mask,-torch.inf)
        threshold=torch.topk(z,50,dim=-1).values[:,-1:]
        z=z.masked_fill(z<threshold,-torch.inf)
        vals,indices=torch.sort(z,descending=True,dim=-1)
        beyond=vals.softmax(-1).cumsum(-1)>.9
        beyond=torch.cat((torch.zeros_like(beyond[:,:1]),beyond[:,:-1]),dim=-1)
        z=z.masked_fill(beyond.scatter(1,indices,beyond),-torch.inf)
        uniform=self.uniforms.index_select(1,position-1)[:,0]
        token=self.d.draw(z.softmax(-1),uniform)
        edge_token=allowed_now&(token!=self.eos)
        self.failure.logical_or_(decode&~possible)
        self.alive.logical_and_(edge_token|prefill|~within)
        old=self.tokens.index_select(0,position)[0]
        forced=self.prompt.index_select(0,position)[0]
        emitted=torch.where(prefill,forced,token)
        self.tokens.index_copy_(0,position,torch.where(within,emitted,old)[None])
        index=self.reverse.gather(0,token)
        self.fst.copy_(torch.where((self.phase==0)&edge_token,index,self.fst))
        self.snd.copy_(torch.where((self.phase==1)&edge_token,index,self.snd))
        touched=(self.nodes[None,:]==self.fst[:,None])|(self.nodes[None,:]==self.snd[:,None])
        self.cover.logical_or_(touched&((self.phase==2)&edge_token)[:,None])
        self.phase.copy_(torch.where(edge_token,(self.phase+1)%3,self.phase))
        self.current.copy_(emitted)
        self.logits.copy_(self.transformer(cache_pos,cap))
        self.count.add_(1)

    @torch.inference_mode()
    def grouped(self,items,publish,compact=None):
        assert len(items)==self.pools
        capture_start=perf_counter()
        for cap in (112,222,416):
            self.compile(cap,8)
        capture=perf_counter()-capture_start
        t=perf_counter()
        self.phase.fill_(1)
        self.fst.zero_()
        self.snd.zero_()
        self.cover.zero_()
        self.alive.fill_(True)
        self.failure.fill_(False)
        self.tokens.fill_(self.eos)
        self.prompt.fill_(self.eos)
        props,syms,tapes,lengths,counts=[],[],[],[],[]
        for group,(_,target,seed) in enumerate(items):
            prompt,p,s=self.d.setup(target,self.draws)
            state=self.d.Prefix(self.d.g)
            for tok in prompt[1:]:
                state.append(self.d.g.itos[tok])
            assert state.phase=="second" and state.u==0
            props.append(p)
            syms.append(s)
            lengths.extend([len(prompt)]*self.draws)
            counts.extend([state.n]*self.draws)
            first=group*self.draws
            self.prompt[:len(prompt),first:first+self.draws].copy_(torch.tensor(prompt,device="cuda")[:,None])
            tapes.append(np.random.default_rng(seed).random((self.draws,416)))
        self.prompt_end.copy_(torch.tensor(lengths,device="cuda"))
        self.atom_count.copy_(torch.tensor(counts,device="cuda"))
        self.uniforms.copy_(torch.tensor(np.concatenate(tapes),device="cuda"))
        self.kv.prefill(torch.cat(props),torch.cat(syms))
        self.tokens[0].copy_(self.prompt[0])
        self.logits.copy_(self.kv.step(0,self.prompt[0,:,None])[:,0])
        self.d.hidden.clear()
        self.count.fill_(1)
        position=1
        published=set()
        engine=self
        cohort=list(range(len(items)))
        migrations=0
        migration_capture=0.
        while len(published)<self.pools:
            cap=next((j for j in (112,222,416) if j>=position+9),416)
            engine.graphs[(cap,8)].replay()
            position+=8
            active=engine.alive.reshape(engine.pools,self.draws).any(1).tolist()
            for group,original in enumerate(cohort):
                ordinal,target,seed=items[original]
                if original in published or (active[group] and position<416):
                    continue
                first=group*self.draws
                last=first+self.draws
                fail=engine.failure[first:last].tolist()
                full=engine.tokens[:,first:last].T.tolist()
                rows=[]
                for i,sequence in enumerate(full):
                    present=sequence.index(self.eos) if self.eos in sequence else len(sequence)
                    stop="DEAD_END" if fail[i] else "EOS" if present<416 else "LENGTH_LIMIT"
                    orig_slot=original*self.draws+i
                    rows.append(self.d.row(sequence[:present],seed,i,target,tapes[original][i],stop,
                                           present-lengths[orig_slot]+int(stop=="EOS")))
                end=perf_counter()
                publish(ordinal,dict(target=target["structure_group"],seed=seed,mode="grouped",
                    wall_s=end-t,start=t,end=end,capture_s=capture if not published else 0.,
                    requests=self.draws,native=sum(x["native_parse"] for x in rows),
                    migrations=migrations,migration_capture_s=migration_capture),rows)
                published.add(original)
            if compact and position+16<416:
                keep=[i for i,original in enumerate(cohort) if original not in published]
                if 0<len(keep)<engine.pools and len(keep) in compact:
                    dest=compact[len(keep)]
                    if not dest.graphs:
                        tick=perf_counter()
                        for capacity in (112,222,416):
                            dest.compile(capacity,8)
                        migration_capture+=perf_counter()-tick
                    engine.migrate(dest,keep,position)
                    cohort=[cohort[i] for i in keep]
                    engine=dest
                    migrations+=1


def main():
    parser=ArgumentParser()
    for name in ("repo","ref","roster","out"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--weights",type=int,required=True)
    parser.add_argument("--seed",type=int,required=True)
    parser.add_argument("--draws",type=int,default=3)
    parser.add_argument("--groups",type=int,default=4)
    parser.add_argument("--mode",choices=("bucket8","grouped","compacted"),required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.fp32_precision="ieee"
    setup=perf_counter()
    env=model_env(args.repo,args.ref,args.weights,incremental=True)
    dec=Decoder(env)
    dec.base_seed=args.weights
    group_mode=args.mode!="bucket8"
    with torch.inference_mode():
        engine=GroupedLoop(dec,args.groups,args.draws) if group_mode else DeviceLoop(dec,args.draws)
        compact={k:GroupedLoop(dec,k,args.draws) for k in (1,2)} if args.mode=="compacted" else None
    roster=json.loads(args.roster.read_bytes())
    items=[(i,row,args.seed+i) for i,row in enumerate(roster)]
    if group_mode and len(items)%args.groups:
        parser.error("The roster must have a whole number of grouped CUDA batches")
    metrics=[]
    def publish(i,result,rows):
        final=args.out/f"pool_{i:03d}.json"
        temporary=final.with_suffix(".tmp")
        temporary.write_text(json.dumps(dict(metrics=result,requests=rows),indent=2)+"\n")
        temporary.replace(final)
        metrics.append(dict(**result,published=perf_counter(),index=i))
    started=perf_counter()
    if group_mode:
        for i in range(0,len(items),args.groups):
            engine.grouped(items[i:i+args.groups],publish,compact=compact)
    else:
        for ordinal,target,seed in items:
            publish(ordinal,*engine.run(target,seed,"bucket8"))
    ended=perf_counter()
    (args.out/"results.json").write_text(json.dumps(dict(gpu=torch.cuda.get_device_name(),weights=env[-1],
        started=started,setup=setup,ended=ended,max_allocated_bytes=torch.cuda.max_memory_allocated(),
        max_reserved_bytes=torch.cuda.max_memory_reserved(),measurements=metrics),indent=2)+"\n")


if __name__=="__main__":
    main()
