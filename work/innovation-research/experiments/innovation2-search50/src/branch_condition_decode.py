"""Paired MatterGPT C2 continuations with exact per-stream reuse during prefix processing."""
import argparse
import ast
import csv
import hashlib
import importlib.util
import json
from itertools import product
from collections import OrderedDict
from pathlib import Path
import re
from statistics import median
import subprocess
import sys
from time import perf_counter

import numpy as np
import torch
from torch.nn import functional as F

p=argparse.ArgumentParser()
for name in ("repo","reference","output"):
    p.add_argument(name,type=Path)
p.add_argument("--device",default="cuda:0")
p.add_argument("--scans",type=int,default=1)
p.add_argument("--workload",choices=("natural","completion","late","both","all"),default="both")
p.add_argument("--pool-id",type=int,nargs="+",default=[0,1,2,3])
p.add_argument("--grid",type=int,default=4)
p.add_argument("--seed",type=int,default=4835050)
p.add_argument("--stream-share-decode",action="store_true")
p.add_argument("--variants",default="")
p.add_argument("--resident-experiment",action="store_true")
p.add_argument("--numerical-audit",action="store_true")
p.add_argument("--student-steps",type=int)
p.add_argument("--student-eval-count",type=int,default=4)
p.add_argument("--decoder-probes",action="store_true")
p.add_argument("--serving-probes",action="store_true")
p.add_argument("--flashinfer-probe",action="store_true")
p.add_argument("--source-pools",type=Path)
p.add_argument("--roster",type=Path)
p.add_argument("--kv-budget-mib",type=int,nargs="+")
p.add_argument("--reserve-suffix",type=int)
p.add_argument("--elastic-overflow",choices=("whole","unfinished","compare"),default="whole")
p.add_argument("--pipeline-mode",choices=("dense","branch","compact_prefix"))
p.add_argument("--credit-dir",type=Path)
p.add_argument("--pool-limit",type=int)
p.add_argument("--cache-mib",type=int,default=64)
a=p.parse_args()
device=torch.device(a.device)
torch.set_num_threads(1)
torch.set_num_interop_threads(1)
torch.backends.cuda.matmul.fp32_precision="ieee" if device.type=="cuda" else torch.backends.cuda.matmul.fp32_precision
archive=a.repo/"archive/project/experiments"
phase=lambda n:next(archive.glob(f"P{n}_*"))
assets=a.reference/"local_runs/run-fetch-resumed/assets"
upstream=assets/"SLICES-v4.0.2"
sys.path[:0]=[str(archive/"P30_constrained_curriculum/src"),str(a.repo/"archive/project/p15_20261122/src"),
              str(upstream/"src"),str(phase(107)/"src")]
from constraints import Grammar
from kv_cache_compaction import SlotKV
from mask30 import Masks, Prefix

sha=lambda data:hashlib.sha256(data).hexdigest()
gfile=phase(100)/"manifests/vocabulary.json"
mfile=upstream/"MatterGPT/1_train_generate/model.py"
assert sha(gfile.read_bytes())=="55027afe9651cf41aa0736e58649a942cd8147cde0ebe054c00b05650a281001"
assert sha(mfile.read_bytes())=="706e9651c0bf704d001d508593deec5cb0b85416605f2553738e3bf7745464cc"
assert subprocess.check_output(["git","-C",upstream,"rev-parse","HEAD"],text=True).strip()=="94ef8e079b69c37138159805e3c701b8df87a5d7"
vocab=json.loads(gfile.read_bytes())
grammar=Grammar(vocab)
spec=importlib.util.spec_from_file_location("frozen_mattergpt", mfile)
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
weights=assets/"weights"
sha_manifest={name:ck for ck,name in (x.split() for x in (weights/"SHA256SUMS").read_text().splitlines())}
filename="mattergpt-p115-mle-seed9301-step2000.pt"
assert sha((weights/filename).read_bytes())==sha_manifest[filename]
model=module.MatterGPT(module.MatterGPTConfig(vocab_size=183,block_size=415,n_layer=8,n_head=8,
                                              n_embd=512,sym_dim=7,num_props=1))
ck=torch.load(weights/filename,map_location="cpu",weights_only=True)
assert (ck["seed"],ck["arm"],ck["step"])==(9301,"MLE",2000)
model.load_state_dict({k.removeprefix("base."):v for k,v in ck["model"].items()},strict=True)
model.eval().to(device)
del ck

def frozen_function(path, name):
    return next(n for n in ast.parse(path.read_bytes()).body if getattr(n,"name",None)==name)

funcs=[frozen_function(a.repo/"archive/project/p15_20261122/src/infer.py","filtered"),
       frozen_function(phase(107)/"src/benchmark.py","draw")]
ns=dict(torch=torch,softmax=torch.softmax)
exec(compile(ast.Module(body=funcs,type_ignores=[]),"frozen_C2_draw","exec"),ns)

def sync():
    if device.type=="cuda":
        torch.cuda.synchronize()

class PrefixLRU:
    def __init__(self, maximum):
        self.limit=maximum
        self.data=OrderedDict()
        self.size=0
        self.peak=0
        self.hits=0
        self.misses=0

    def get(self,key):
        if key not in self.data:
            self.misses+=1
            return None
        self.hits+=1
        self.data.move_to_end(key)
        return self.data[key][0]

    def put(self,key,entry):
        tensors=[entry[0],*(x for pair in entry[1] for x in pair)]
        cost=sum(x.numel()*x.element_size() for x in tensors)
        if key in self.data:
            self.size-=self.data.pop(key)[1]
        if cost>self.limit:
            return
        while self.size+cost>self.limit and self.data:
            _,(_,old)=self.data.popitem(last=False)
            self.size-=old
        self.data[key]=(entry,cost)
        self.size+=cost
        self.peak=max(self.size,self.peak)


class CacheDepthExhausted(Exception):
    pass


class SharedPrefixKV(SlotKV):
    """Build retained layers once for each exact stream-input class."""

    def __init__(self,base,slots,horizon=None):
        super().__init__(base,slots)
        self.horizon=horizon if horizon is not None else base.get_block_size()+1

    def allocate(self):
        if self.storage:
            return
        for branch,layers in enumerate((self.base.blocks_1,self.base.blocks_2)):
            for i,layer in enumerate(layers,start=1):
                heads=layer.attn.n_head
                width=self.base.pos_emb.shape[-1]//heads
                shape=(self.slots,heads,self.horizon,width)
                self.storage[branch,i]=tuple(self.base.pos_emb.new_zeros(shape) for _ in range(2))
        self.highest_bytes=self.allocated_bytes

    def place_prefix(self, branch, layer, k, v, share, active, length):
        for store,values in zip(self.storage[branch,layer],(k,v),strict=True):
            store[:active,:,:length].copy_(values if share is None else values.index_select(0,share))

    def prefix_group(self, tokens, props, syms, prop_keys, sym_keys, mode):
        n=len(props)
        t=tokens.shape[-1]
        base=self.base
        tok=base.tok_emb(tokens)+base.pos_emb[:,:t]+base.type_emb(torch.ones_like(tokens))
        types=torch.zeros((1,1),dtype=torch.long,device=device)
        conditions=(base.prop_nn(props.unsqueeze(1))+base.type_emb(types),
                    base.sym_nn(syms).unsqueeze(1)+base.type_emb(types+2))
        key_sides=(prop_keys,sym_keys)
        outs=[]
        counts=[]
        if mode=="auto":
            reduction=(len(set(prop_keys))+len(set(sym_keys)))/(2*n)
            mode="branch" if t>=32 and reduction<=.75 else "dense"
        factor_readout=(mode=="factor_readout")
        factor_attention=(mode=="factor_attention")
        for branch,layers in enumerate((base.blocks_1,base.blocks_2)):
            keys=key_sides[branch] if mode!="full_key" else list(zip(*key_sides,strict=True))
            representatives=[]
            inverse=[]
            group_id={}
            if mode=="dense":
                representatives=list(range(n))
            else:
                for j,key in enumerate(keys):
                    k=group_id.get(key)
                    if k is None:
                        k=len(representatives)
                        group_id[key]=k
                        representatives.append(j)
                    inverse.append(k)
            selected=torch.tensor(representatives,device=device)
            share=torch.tensor(inverse,device=device) if mode!="dense" and len(representatives)<n else None
            cond=conditions[branch].index_select(0,selected) if len(representatives)<n else conditions[branch]
            h=torch.cat((cond,tok.expand(len(representatives),-1,-1)),dim=1)
            for i,layer in enumerate(layers,start=1):
                b,L,d=h.shape
                attn=layer.attn
                z=layer.ln1(h)
                if factor_attention and i==1 and b>1:
                    def split(x):
                        return x.reshape(len(x),x.shape[1],attn.n_head,d//attn.n_head).transpose(1,2)
                    token_z=z[:1,1:]
                    query,key,value=[split(op(token_z)) for op in (attn.query,attn.key,attn.value)]
                    kc,vc=[split(op(z[:,:1])) for op in (attn.key,attn.value)]
                    scale=(d//attn.n_head)**-.5
                    loc=(query@key.transpose(-1,-2))*scale
                    mask=torch.ones((L-1,L-1),dtype=torch.bool,device=device).tril()
                    loc=loc.masked_fill(~mask,-torch.inf)
                    lse=loc.logsumexp(dim=-1,keepdim=True)
                    mean=torch.softmax(loc,dim=-1)@value
                    condition_logit=(query@kc.transpose(-1,-2))*scale
                    condition_weight=torch.sigmoid(condition_logit-lse)
                    mixture=(1-condition_weight)*mean + condition_weight*vc
                    update=torch.cat((vc,mixture),dim=-2)
                    k=torch.cat((kc,key.expand(b,-1,-1,-1)),dim=-2)
                    v=torch.cat((vc,value.expand(b,-1,-1,-1)),dim=-2)
                else:
                    q,k,v=(op(z).reshape(b,L,attn.n_head,d//attn.n_head).transpose(1,2)
                           for op in (attn.query,attn.key,attn.value))
                    update=F.scaled_dot_product_attention(q,k,v,is_causal=True,dropout_p=0.)
                self.place_prefix(branch,i,k,v,share,n,L)
                h=h+attn.proj(update.transpose(1,2).reshape_as(h))
                h=h+layer.mlp(layer.ln2(h))
            hidden=h[:,-1:,:]
            if factor_readout:
                d=hidden.size(-1)
                hidden=F.linear(hidden,base.linear.weight[:,branch*d:(branch+1)*d],
                                base.linear.bias if branch==0 else None)
            outs.append(hidden if share is None else hidden.index_select(0,share))
            counts.append(len(representatives))
        fused=outs[0]+outs[1] if factor_readout else base.linear(torch.cat(outs,dim=-1))
        return base.head(base.ln_f(fused))[:,0],counts

    def persistent_prefix(self,tokens,props,syms,pkeys,skeys,cache,mode,token_key):
        n=len(props)
        base=self.base
        length=tokens.size(1)+1
        tok=base.tok_emb(tokens)+base.pos_emb[:,:length-1]+base.type_emb(torch.ones_like(tokens))
        bead=torch.zeros((1,1),dtype=torch.long,device=device)
        cond=(base.prop_nn(props.unsqueeze(1))+base.type_emb(bead),
              base.sym_nn(syms).unsqueeze(1)+base.type_emb(bead+2))
        both=list(zip(pkeys,skeys,strict=True))
        scope=(pkeys,skeys) if mode=="resident_branch" else (both,both)
        outputs=[]
        sizes=[]
        for branch,layers in enumerate((base.blocks_1,base.blocks_2)):
            index={}
            entries=[]
            order=[]
            missing=[]
            nodes=[]
            for row,condition in enumerate(scope[branch]):
                key=(branch,token_key,condition)
                if key not in index:
                    index[key]=len(entries)
                    found=cache.get(key)
                    if found is None:
                        missing.append(row)
                        nodes.append((len(entries),key))
                    entries.append(found)
                order.append(index[key])
            sizes.append(len(missing))
            if missing:
                rep=torch.tensor(missing,device=device)
                h=torch.cat((cond[branch].index_select(0,rep),tok.expand(len(missing),-1,-1)),dim=1)
                branch_kv=[]
                for layer in layers:
                    b,L,d=h.shape
                    attn=layer.attn
                    z=layer.ln1(h)
                    q,k,v=(op(z).reshape(b,L,attn.n_head,d//attn.n_head).transpose(1,2)
                           for op in (attn.query,attn.key,attn.value))
                    update=F.scaled_dot_product_attention(q,k,v,is_causal=True,dropout_p=0.)
                    h=h+attn.proj(update.transpose(1,2).reshape_as(h))
                    h=h+layer.mlp(layer.ln2(h))
                    branch_kv.append((k.contiguous(),v.contiguous()))
                for j,(entry_id,key) in enumerate(nodes):
                    entry=(h[j,-1:].contiguous(),[(k[j].clone(),v[j].clone()) for k,v in branch_kv])
                    cache.put(key,entry)
                    entries[entry_id]=entry
            inverse=torch.tensor(order,device=device)
            for layer in range(len(layers)):
                for vid,buf in enumerate(self.storage[branch,layer+1]):
                    stored=torch.stack([entry[1][layer][vid] for entry in entries])
                    buf[:n,:,:length].copy_(stored.index_select(0,inverse))
            outputs.append(torch.stack([entry[0] for entry in entries]).index_select(0,inverse))
        return base.head(base.ln_f(base.linear(torch.cat(outputs,dim=-1))))[:,0],sizes

    def decode_grouped(self, slots, position, tokens, left_keys, right_keys):
        """Advance equal branch states together and copy only the newly added cache slice."""
        n=len(slots)
        base=self.base
        word=base.tok_emb(tokens)+base.pos_emb[0,position]+base.type_emb(torch.ones_like(tokens))
        outputs=[]
        counts=[]
        for branch,(layers,keys) in enumerate(zip((base.blocks_1,base.blocks_2),(left_keys,right_keys),strict=True)):
            reps=[]
            inverse=[]
            lookup={}
            for j,key in enumerate(keys):
                k=lookup.get(key)
                if k is None:
                    k=len(reps)
                    lookup[key]=k
                    reps.append(j)
                inverse.append(k)
            counts.append(len(reps))
            if len(reps)==n:
                indices=torch.as_tensor(slots,device=device)
                h=word
                for i,layer in enumerate(layers,start=1):
                    h=self.block(h,layer,branch,i,indices,position+1,position+2,None,
                                 slots==list(range(n)),True)
                outputs.append(h)
                continue
            logical=torch.tensor(slots,device=device)
            rep_slots=torch.tensor([slots[i] for i in reps],device=device)
            pos=position+1
            h=word.index_select(0,torch.tensor(reps,device=device))
            mapping=torch.tensor(inverse,device=device)
            for i,layer in enumerate(layers,start=1):
                d=h.size(-1)
                attn=layer.attn
                z=layer.ln1(h)
                q,k,v=(op(z).reshape(len(reps),1,attn.n_head,d//attn.n_head).transpose(1,2)
                       for op in (attn.query,attn.key,attn.value))
                values=[]
                for store,x in zip(self.storage[branch,i],(k,v),strict=True):
                    store[:, :,pos].index_copy_(0,logical,x[:,:,0].index_select(0,mapping))
                    values.append(store[:,:,:pos+1].index_select(0,rep_slots))
                update=F.scaled_dot_product_attention(q,*values,is_causal=False,dropout_p=0.)
                h=h+attn.proj(update.transpose(1,2).reshape_as(h))
                h=h+layer.mlp(layer.ln2(h))
            outputs.append(h.index_select(0,mapping))
        return base.head(base.ln_f(base.linear(torch.cat(outputs,dim=-1))))[:,0],counts

class PrefixPackedKV(SharedPrefixKV):
    """Immutable once per conditional group; request-owned K/V only for the suffix."""

    def __init__(self,base,slots,token_length,horizon=None):
        super().__init__(base,slots,horizon)
        self.prefix_length=token_length+1
        self.prefixes={}
        self.owner={}

    def allocate(self):
        max_suffix=self.horizon-self.prefix_length
        for b,layers in enumerate((self.base.blocks_1,self.base.blocks_2)):
            for i,layer in enumerate(layers,start=1):
                heads=layer.attn.n_head
                width=self.base.pos_emb.shape[-1]//heads
                shape=(self.slots,heads,max_suffix,width)
                self.storage[b,i]=tuple(self.base.pos_emb.new_empty(shape) for _ in range(2))

    @property
    def allocated_bytes(self):
        prefix_bytes=sum(x.numel()*x.element_size() for pair in self.prefixes.values() for x in pair)
        maps=sum(x.numel()*x.element_size() for x in self.owner.values())
        return super().allocated_bytes+prefix_bytes+maps

    def place_prefix(self, branch, layer, k, v, share, active, length):
        assert length==self.prefix_length
        self.prefixes[branch,layer]=(k.contiguous(),v.contiguous())
        if branch not in self.owner:
            self.owner[branch]=torch.arange(active,device=device) if share is None else share

    def decode(self,slots,positions,tokens):
        from split_kv_attention import attend

        assert len(set(positions))==1
        idx=positions[0]
        used=idx-self.prefix_length+2
        assert 0<used<=self.base.get_block_size()+1-self.prefix_length
        active=torch.tensor(slots,device=device)
        base=self.base
        tok=base.tok_emb(tokens)+base.pos_emb[0,idx]+base.type_emb(torch.ones_like(tokens))
        outputs=[]
        for b,layers in enumerate((base.blocks_1,base.blocks_2)):
            h=tok
            for i,layer in enumerate(layers,start=1):
                n,_,d=h.shape
                heads=layer.attn.n_head
                z=layer.ln1(h)
                attn=layer.attn
                q,k,v=(func(z).reshape(n,heads,d//heads).contiguous() for func in (attn.query,attn.key,attn.value))
                name=(b,i)
                suffix=self.storage[name]
                for store,values in zip(suffix,(k,v),strict=True):
                    store[:, :,used-1].index_copy_(0,active,values)
                updated=attend(q,self.prefixes[name],suffix,self.owner[b],active,used)
                h=h+attn.proj(updated.reshape(n,1,d))
                h=h+layer.mlp(layer.ln2(h))
            outputs.append(h)
        return base.head(base.ln_f(base.linear(torch.cat(outputs,dim=-1))))


source=a.repo/"experiments/GPU_RECON_4090"
roster={r["structure_group"]:r for r in json.loads((a.roster or source/"datasets/D_dev.local.json").read_bytes())}
candidate_source=a.source_pools or source/"baselines/g01-full-generation"
systems=("triclinic","monoclinic","orthorhombic","tetragonal","trigonal","hexagonal","cubic")
masker=Masks(grammar)
bos,eos=grammar.stoi[">"],grammar.stoi["<"]

def load_queue(pool_id,work):
    data=json.loads((candidate_source/f"pool_{pool_id:03d}.json").read_bytes())
    item=next(x for x in data["requests"] if x["native_parse"])
    target=roster[item["target_id"]]
    words=target["raw"].split()
    j=next(i for i,t in enumerate(words) if re.fullmatch(r"\d+",t))
    width=j+1
    history=item["slices"].split()
    assert history[:width]==words[:j]+["0"]
    if work in ("completion","late"):
        desired=min(len(history)-15,width+75) if work=="completion" else len(history)-15
        width+=((max(0,desired-width)//3)*3)
    return target, [bos]+[grammar.stoi[w] for w in history[:width]]

@torch.inference_mode()
def operate(target,tokens,seed,mode,state_cache=None,condition_shift=0.,lane_ids=None,horizon=None,
            return_overflows=False):
    grid=a.grid
    pvals=[round(float(target["property"])+condition_shift+(.10*(x-(grid-1)/2)),6) for x in range(grid)]
    base_system=systems.index(target["phase"])
    svals=[(i+base_system)%len(systems) for i in range(grid)]
    full_pairs=list(product(pvals,svals))
    lane_ids=list(range(len(full_pairs))) if lane_ids is None else lane_ids
    pairs=[full_pairs[i] for i in lane_ids]
    n=len(pairs)
    pp,ss=zip(*pairs,strict=True)
    props=torch.tensor(pp,dtype=torch.float32,device=device)[:,None]
    sym=torch.eye(7,device=device)[list(ss)]
    x=torch.tensor([tokens],device=device,dtype=torch.long)
    tape=np.random.default_rng(seed).random((len(full_pairs),416))[lane_ids]
    uniforms=torch.as_tensor(tape,dtype=torch.float64,device=device)
    state=[Prefix(grammar) for _ in pairs]
    for r in state:
        for count,token in enumerate(tokens[1:]):
            assert token in masker.allowed_ids(r,415-count)
            r.append(grammar.itos[token])
    outcomes=[list(tokens) for _ in pairs]
    status=["LIMIT"]*n
    slots=list(range(n))
    propkeys=[np.float32(v).tobytes() for v in pp]
    key_st=[0]*n
    decode_scan=[0,0]
    potential_scan=[0,0]
    keymap={}
    cache=PrefixPackedKV(model,n,len(tokens),horizon) if mode=="compact_prefix" else SharedPrefixKV(model,n,horizon)
    cache.allocate()
    sync()
    start=perf_counter()
    prior_hits=state_cache.hits if state_cache else 0
    if state_cache is not None:
        logits,prefill_counts=cache.persistent_prefix(x,props,sym,propkeys,ss,state_cache,mode,tuple(tokens))
    else:
        pre_mode="branch" if mode in ("decode_share","shared_mask","compact_prefix") else mode
        logits,prefill_counts=cache.prefix_group(x,props,sym,propkeys,ss,pre_mode)
    sync()
    prefill=perf_counter()-start
    position=len(tokens)
    mask_wall=0.
    evaluated=0
    while slots and position<=415:
        t_mask=perf_counter()
        if mode=="shared_mask":
            allowed_rows={}
            allowed=[]
            for j in slots:
                prefix_id=key_st[j]
                if prefix_id not in allowed_rows:
                    allowed_rows[prefix_id]=masker.allowed_ids(state[j],416-position)
                allowed.append(allowed_rows[prefix_id])
        else:
            allowed=[masker.allowed_ids(state[j],416-position) for j in slots]
        mask=np.zeros((len(slots),len(grammar.stoi)),dtype=bool)
        for i,ids in enumerate(allowed):
            mask[i,list(ids) if ids else [eos]]=True
        mask_wall+=perf_counter()-t_mask
        logits=logits.masked_fill(~torch.as_tensor(mask,device=device),-torch.inf)
        filtered=ns["filtered"](logits/.9,50,.9)
        selected=ns["draw"](torch.softmax(filtered,dim=-1),uniforms[slots,position-1]).tolist()
        evaluated+=len(slots)
        keep=[]
        follow=[]
        for j, token, legal in zip(slots,selected,allowed,strict=True):
            if not legal:
                status[j]="DEAD_END"
                continue
            outcomes[j].append(token)
            if token==eos:
                status[j]="EOS"
            elif position<415:
                state[j].append(grammar.itos[token])
                key=key_st[j],token
                if key not in keymap:
                    keymap[key]=len(keymap)+1
                key_st[j]=keymap[key]
                keep.append(j)
                follow.append(token)
        slots=keep
        if slots:
            if position+1>=cache.horizon:
                if return_overflows:
                    for j in slots:
                        status[j]="KV_OVERFLOW"
                    break
                raise CacheDepthExhausted(cache.allocated_bytes)
            raw_inputs=torch.tensor(follow,device=device)[:,None]
            left=[(propkeys[j],key_st[j]) for j in slots]
            right=[(ss[j],key_st[j]) for j in slots]
            possible=[len(set(keys)) for keys in (left,right)]
            potential_scan=[x+y for x,y in zip(potential_scan,possible,strict=True)]
            if mode=="decode_share" and min(possible)<len(slots):
                logits,used=cache.decode_grouped(slots,position,raw_inputs,left,right)
            else:
                logits=cache.decode(slots,[position]*len(slots),raw_inputs)[:,0]
                used=[len(slots),len(slots)]
            decode_scan=[x+y for x,y in zip(decode_scan,used,strict=True)]
        position+=1
    sync()
    wall=perf_counter()-start
    result=[]
    for j,(seq,st) in enumerate(zip(outcomes,status,strict=True)):
        text=" ".join(grammar.itos[token] for token in seq[1:] if token!=eos)
        result.append(dict(id=lane_ids[j],status=st,native=bool(grammar.native(text)) if st=="EOS" else False,
                           tokens=len(seq)-len(tokens),output_sha256=sha(text.encode()),slices=text,
                           condition=pp[j],system=systems[ss[j]],rng_sha256=sha(tape[j].tobytes())))
    return result,dict(prefill_s=prefill,wall_s=wall,mask_wall_s=mask_wall,requests=n,
                       prefill_condition_rows=sum(prefill_counts),decode_condition_rows=sum(decode_scan),
                       decode_rows=evaluated,potential_decode_condition_rows=sum(potential_scan),
                       cache_allocated_bytes=cache.allocated_bytes,native_success=sum(r["native"] for r in result),
                       cache_hits=state_cache.hits-prior_hits if state_cache else 0,
                       resident_cache_bytes=state_cache.size if state_cache else 0)

a.output.mkdir(parents=True,exist_ok=False)
if a.numerical_audit:
    from numerical_audit import run
    run(model,device,candidate_source,roster,systems,grammar,masker,Prefix,ns["filtered"],ns["draw"],a.output,a.seed,sync)
    raise SystemExit(0)

if a.student_steps:
    from student_lab import run
    run(model,device,a.reference,source,roster,systems,grammar,masker,Prefix,
        ns["filtered"],ns["draw"],a.output,a.seed,sync,a.student_steps,a.student_eval_count)
    raise SystemExit(0)

if a.serving_probes:
    from serving_probes import run
    run(a,model,SharedPrefixKV,load_queue,grammar,systems,sync)
    raise SystemExit(0)

if a.decoder_probes:
    from graph_and_decode_probes import run
    run(model,device,candidate_source,roster,systems,grammar,masker,Prefix,ns["filtered"],ns["draw"],a.output,a.seed)
    raise SystemExit(0)

if a.kv_budget_mib:
    if a.pipeline_mode:
        from budget_confirmation import publish_live
        publish_live(a,load_queue,operate,sync)
    else:
        from budget_confirmation import run
        run(a,load_queue,operate,sync,CacheDepthExhausted)
    raise SystemExit(0)

extras=a.variants.split(",") if a.variants else []
assert set(extras)<={"auto","factor_readout","factor_attention","shared_mask","compact_prefix"}
tagmodes=(["dense","branch","resident_full","resident_branch"] if a.resident_experiment else
          ["dense","full_key","branch"]+(["decode_share"] if a.stream_share_decode else [])+extras)
pending=[(pid,work) for pid in a.pool_id for work in ("natural","completion","late")
         if a.workload in (work,"all") or (a.workload=="both" and work!="late")]
assert a.grid>=2 and a.grid<=7
rows=[]
with torch.inference_mode():
    for group,(pid,work) in enumerate(pending):
        persistent={name:PrefixLRU(a.cache_mib*2**20) for name in tagmodes if name.startswith("resident_")}
        target,prompt=load_queue(pid,work)
        # Warm up the same shape with a private sequence of random draws.
        operate(target,prompt,a.seed+13100,"dense")
        if "compact_prefix" in tagmodes:
            operate(target,prompt,a.seed+13100,"compact_prefix")
        for repetition in range(a.scans):
            # Rotation balances order while preserving identical tapes between arms.
            order=tagmodes[repetition%len(tagmodes):]+tagmodes[:repetition%len(tagmodes)]
            results={}
            elapsed={}
            for mode in order:
                shift=.013*repetition if a.resident_experiment else 0.
                results[mode],elapsed[mode]=operate(target,prompt,a.seed+group*1049+repetition,mode,
                                                     persistent.get(mode),shift)
            reference=results["dense"]
            for mode in tagmodes:
                items=results[mode]
                paired=sum(x["output_sha256"]==y["output_sha256"] and x["status"]==y["status"]
                           for x,y in zip(reference,items,strict=True))
                entry=dict(pool=pid,target=target["structure_group"],workload=work,prefix=len(prompt),
                           repetition=repetition,mode=mode,paired_equal=paired,**elapsed[mode])
                rows.append(entry)
                record=a.output/f"{pid:02d}-{work}-{repetition}-{mode}.json"
                record.write_text(json.dumps(items,ensure_ascii=False,indent=2)+"\n")
                print(json.dumps(entry),flush=True)
with (a.output/"metrics.csv").open("w") as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
    w.writeheader(); w.writerows(rows)
(a.output/"identity.json").write_text(json.dumps(dict(model=filename,checksum=sha_manifest[filename],
     torch=torch.__version__,device=str(device),gpu=torch.cuda.get_device_name(device) if device.type=="cuda" else None,
     grid=a.grid,seed=a.seed,control="frozen P107 SlotKV one-token continuation; dense parallel causal prefill",
     completion_scope="partial sequences from development outputs, not free-generation prompt"),indent=2)+"\n")
