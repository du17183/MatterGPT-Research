"""Capture packed MatterGPT, exact fixed-composition C2 and the sampler together."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter
import sys

import numpy as np
import torch
from torch.nn import functional as F

from exclusion_decode import Decoder, Packed, model_env


class DeviceLoop:
    def __init__(self, decoder, b):
        self.d=decoder
        self.size=b
        self.kv=Packed(decoder.model,b,"packed")
        self.model=self.kv.model
        grammar=decoder.g
        self.eos=grammar.stoi["<"]
        def zeros(*shape,dtype=torch.long):
            return torch.zeros(shape,device="cuda",dtype=dtype)
        self.phase=zeros(b)
        self.atom_count=zeros(1)
        self.fst=zeros(b)
        self.snd=zeros(b)
        self.alive=zeros(b,dtype=torch.bool)
        self.failure=zeros(b,dtype=torch.bool)
        self.count=zeros(1)
        self.tokens=zeros(416,b)
        self.logits=zeros(b,len(grammar.stoi),dtype=torch.float32)
        self.uniforms=zeros(b,416,dtype=torch.float64)
        self.current=zeros(b)
        self.mask_register=zeros(b,len(grammar.stoi),dtype=torch.bool)
        index_ids=[grammar.stoi[str(i)] for i in range(len(grammar.indices))]
        self.nodes=torch.arange(len(index_ids),device="cuda")
        self.index_ids=torch.as_tensor(index_ids,device="cuda")
        self.reverse=zeros(len(grammar.stoi))
        self.reverse[self.index_ids]=self.nodes
        self.images=torch.as_tensor(sorted(grammar.stoi[x] for x in grammar.labels),device="cuda")
        self.cover=zeros(b,len(index_ids),dtype=torch.bool)
        self.depth_range=torch.arange(self.kv.depth,device="cuda")
        self.graphs={}

    @staticmethod
    def lower(n):
        return 3*((n.clamp_min(0)+1)//2)

    def legal_mask(self):
        n=self.atom_count
        i=self.nodes[None,:]
        left=416-self.count
        unseen=(~self.cover).long()
        missing=n-self.cover.long().sum(-1)
        phase1=self.phase==1
        w=unseen.gather(1,self.fst[:,None])
        z=unseen.gather(1,self.snd[:,None])
        distinct=self.fst!=self.snd
        c0=3+self.lower(missing[:,None]-unseen-1)
        c1=2+self.lower(missing[:,None]-unseen-w*(i!=self.fst[:,None]))
        c2=1+self.lower(missing-w[:,0]-z[:,0]*distinct)
        endpoints=(i<n)&((self.phase<2)[:,None])&(left>=torch.where(phase1[:,None],c1,c0))
        images=(self.phase==2)&(left>=c2)
        eos=(self.phase==0)&(missing==0)
        self.mask_register.zero_()
        self.mask_register.index_copy_(1,self.index_ids,endpoints)
        self.mask_register.index_copy_(1,self.images,images[:,None].expand(-1,len(self.images)))
        self.mask_register[:,self.eos].copy_(eos)
        return self.mask_register

    def transformer(self,index, cap):
        b=self.size
        p=self.model.pos_emb[0].index_select(0,index)
        t=self.current[:,None]
        x=(self.model.tok_emb(t)+p+self.model.type_emb(torch.ones_like(t)))[:,0].expand(2,-1,-1)
        causal=self.depth_range[:cap]<=index+1
        for weights,cache in zip(self.kv.layers,self.kv.cache,strict=True):
            dim=x.shape[-1]
            heads=weights["modules"][0].attn.n_head
            head=dim//heads
            qkv=self.kv.project(self.kv.normalize(x,weights["ln1"]),weights["qkv"])
            q,k,v=(z.reshape(2,b,heads,1,head) for z in qkv.split(dim,dim=-1))
            keys,values=cache[0],cache[1]
            keys.index_copy_(3,index+1,k)
            values.index_copy_(3,index+1,v)
            y=F.scaled_dot_product_attention(q.reshape(2*b,heads,1,head),
                    keys[..., :cap,:].reshape(2*b,heads,cap,head),
                    values[..., :cap,:].reshape(2*b,heads,cap,head),
                    attn_mask=causal[None,None,None,:],dropout_p=0.)
            x=x+self.kv.project(y.reshape(2,b,dim),weights["proj"])
            x=x+self.kv.project(F.gelu(self.kv.project(self.kv.normalize(x,weights["ln2"]),weights["up"])),
                                  weights["down"])
        return self.model.head(self.model.ln_f(self.model.linear(torch.cat(tuple(x),-1))))

    def step(self,cap):
        # The terminal guard also makes an unrolled block safe at the final position.
        here=self.count.clamp_max(415)
        token_index=here.clamp_max(414)
        # Past the horizon an unroll is masked, but keeps a legal cache index.
        cache_pos=token_index.clamp_max(cap-2)
        within=self.count<416
        allow=self.legal_mask()
        possible=allow.any(1)
        allowed_now=self.alive & possible & within
        safe=allow & allowed_now[:,None]
        safe[:,self.eos].logical_or_(~allowed_now)
        z=(self.logits/.9).masked_fill(~safe,-torch.inf)
        # Every post-composition support is bounded by max(atom_count, 27).
        # Keep the top-k formula for atom vocabularies that may exceed 50.
        k=torch.topk(z,50,dim=-1).values[:,-1:]
        z=z.masked_fill(z<k,-torch.inf)
        vals,idx=torch.sort(z,descending=True,dim=-1)
        beyond=vals.softmax(-1).cumsum(-1)>.9
        beyond=torch.cat((torch.zeros_like(beyond[:,:1]),beyond[:,:-1]),dim=-1)
        z=z.masked_fill(beyond.scatter(1,idx,beyond),-torch.inf)
        probability=z.softmax(-1)
        uniform=self.uniforms.index_select(1,here-1)[:,0]
        t=self.d.draw(probability,uniform)
        valid=allowed_now&(t!=self.eos)
        end=t==self.eos
        self.failure.logical_or_(self.alive & ~possible & within)
        self.alive.logical_and_(valid)
        previous=self.tokens.index_select(0,here)[0]
        emitted=torch.where(within,torch.where(allowed_now,t,self.eos),previous)
        self.tokens.index_copy_(0,here,emitted[None])
        edge=(self.phase==0)&valid
        second=(self.phase==1)&valid
        image=(self.phase==2)&valid
        index=self.reverse.gather(0,t)
        self.fst.copy_(torch.where(edge,index,self.fst))
        self.snd.copy_(torch.where(second,index,self.snd))
        touched=(self.nodes[None,:]==self.fst[:,None]) | (self.nodes[None,:]==self.snd[:,None])
        self.cover.logical_or_(touched&image[:,None])
        self.phase.copy_(torch.where(valid,(self.phase+1)%3,self.phase))
        self.current.copy_(torch.where(end,self.eos,t))
        self.logits.copy_(self.transformer(cache_pos,cap))
        self.count.add_(1)

    def compile(self,cap,chunk):
        key=(cap,chunk)
        if key in self.graphs:
            return
        self.count.fill_(30)
        self.alive.fill_(False)
        self.phase.fill_(1)
        self.atom_count.fill_(1)
        self.uniforms.fill_(.5)
        self.current.fill_(self.eos)
        torch.cuda.synchronize()
        side=torch.cuda.Stream()
        side.wait_stream(torch.cuda.current_stream())
        with torch.cuda.stream(side):
            self.step(cap)
        side.synchronize()
        obj=torch.cuda.CUDAGraph()
        with torch.cuda.graph(obj,stream=side):
            for _ in range(chunk):
                self.step(cap)
        torch.cuda.synchronize()
        self.d.hidden.clear()
        self.graphs[key]=obj

    @torch.inference_mode()
    def run(self,target, seed, mode):
        prompt,prop,sym=self.d.setup(target,self.size)
        x=self.d.Prefix(self.d.g)
        for t in prompt[1:]:
            x.append(self.d.g.itos[t])
        assert x.phase=="second" and x.u==0
        tapes=np.random.default_rng(seed).random((self.size,416))
        bucket=(112,222,416) if mode in ("bucket8","adaptive") else (416,)
        chunks=(4,8) if mode=="adaptive" else ({
            "eager1":1,"graph1":1,"graph4":4,"graph8":8,"bucket8":8}[mode],)
        block=chunks[-1]
        compiled=mode!="eager1"
        torch.cuda.synchronize()
        cold=perf_counter()
        if compiled:
            for cap in bucket:
                for block in chunks:
                    self.compile(cap,block)
        torch.cuda.synchronize()
        cold=perf_counter()-cold
        t=perf_counter()
        self.phase.fill_(1)
        self.atom_count.fill_(x.n)
        self.fst.zero_()
        self.snd.zero_()
        self.cover.zero_()
        self.alive.fill_(True)
        self.failure.fill_(False)
        self.tokens.fill_(self.eos)
        self.tokens[:len(prompt)].copy_(torch.tensor(prompt,device="cuda")[:,None])
        self.uniforms.copy_(torch.tensor(tapes,device="cuda"))
        self.kv.prefill(prop,sym)
        for i,tok in enumerate(prompt):
            z=self.kv.step(i,torch.full((self.size,1),tok,device="cuda",dtype=torch.long))
        self.d.hidden.clear()
        self.logits.copy_(z[:,0])
        self.count.fill_(len(prompt))
        position=len(prompt)
        launches=0
        small_blocks=0
        active_count=self.size
        while position<416:
            block=chunks[0] if active_count*2<self.size else chunks[-1]
            cap=next((j for j in bucket if j>=position+block+1),416)
            if compiled:
                self.graphs[(cap,block)].replay()
            else:
                self.step(cap)
            position+=block
            launches+=1
            small_blocks+=int(block<chunks[-1])
            active_count=int(self.alive.sum()) if mode=="adaptive" else int(self.alive.any())*self.size
            if not active_count:
                break
        torch.cuda.synchronize()
        end_forward=perf_counter()
        self.d.hidden.clear()
        full=self.tokens.T.tolist()
        fail=self.failure.tolist()
        rows=[]
        for i,sequence in enumerate(full):
            present=sequence.index(self.eos) if self.eos in sequence else len(sequence)
            stop="DEAD_END" if fail[i] else "EOS" if present<416 else "LENGTH_LIMIT"
            rows.append(self.d.row(sequence[:present],seed,i,target,tapes[i],stop,present-len(prompt)+int(stop=="EOS")))
        end=perf_counter()
        return dict(target=target["structure_group"],seed=seed,mode=mode,wall_s=end-t,start=t,end=end,capture_s=cold,
                    native_and_result_readback_s=end-end_forward,
                    launches=launches,chunk=chunks[-1],short_blocks=small_blocks,
                    requests=self.size,native=sum(x["native_parse"] for x in rows)),rows


def main():
    p=ArgumentParser()
    for name in ("repo","ref","roster","out"):
        p.add_argument(name,type=Path)
    p.add_argument("--mode",nargs="+",default=("host","eager1","graph1","graph4","graph8","bucket8"))
    p.add_argument("--batch",type=int,default=8)
    p.add_argument("--seed",type=int,default=924230)
    p.add_argument("--base-seed",type=int,default=9302)
    p.add_argument("--targets",type=int,default=8)
    p.add_argument("--publish-directly",action="store_true")
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    assert not args.publish_directly or len(args.mode)==1
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.fp32_precision="ieee"
    env=model_env(args.repo,args.ref,args.base_seed,incremental=True)
    dec=Decoder(env)
    dec.base_seed=args.base_seed
    with torch.inference_mode():
        gpu=DeviceLoop(dec,args.batch) if set(args.mode)!={"host"} else None
    panel=json.loads(args.roster.read_bytes())[:args.targets]
    records=[]
    for j,target in enumerate(panel):
        seed=args.seed+j
        for mode in args.mode[::1 if j%2==0 else -1]:
            if mode=="host":
                totals,rows=dec.pool(target,args.batch,seed,"iid",0)
                totals["mode"]=mode
            else:
                totals,rows=gpu.run(target,seed,mode)
            if args.publish_directly:
                folder=args.out
            else:
                folder=args.out/mode
                folder.mkdir(exist_ok=True)
            f=folder/f"pool_{j:03d}.json"
            temp=f.with_suffix(".tmp")
            temp.write_text(json.dumps(dict(metrics=totals,requests=rows),indent=2)+"\n")
            temp.replace(f)
            records.append(totals)
            print(json.dumps(totals),flush=True)
    (args.out/"results.json").write_text(json.dumps(dict(measurements=records,weights=env[-1],
        device=torch.cuda.get_device_name()),indent=2)+"\n")


if __name__=="__main__":
    main()
