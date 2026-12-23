"""Test exact reuse of an unaffected stream under condition changes."""
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from time import perf_counter
from statistics import median

import torch

repo, reference, out = map(Path, sys.argv[1:4])
device=torch.device(sys.argv[4] if len(sys.argv)>4 else "cpu")
native_prefix_only=len(sys.argv)>5 and sys.argv[5]=="native-prefix"
torch.set_num_threads(1)
torch.set_num_interop_threads(1)
weights=reference/"local_runs/run-fetch-resumed/assets/weights"
model_file=reference/"local_runs/run-fetch-resumed/assets/SLICES-v4.0.2/MatterGPT/1_train_generate/model.py"
digest=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
assert digest(model_file)=="706e9651c0bf704d001d508593deec5cb0b85416605f2553738e3bf7745464cc"
hashes={filename:sha for sha,filename in (x.split() for x in (weights/"SHA256SUMS").read_text().splitlines())}
checkpoint=weights/"mattergpt-p115-mle-seed9301-step2000.pt"
assert digest(checkpoint)==hashes[checkpoint.name]
spec=importlib.util.spec_from_file_location("frozen_mattergpt",model_file)
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
cfg=m.MatterGPTConfig(vocab_size=183,block_size=415,n_layer=8,n_head=8,n_embd=512,sym_dim=7,num_props=1)
model=m.MatterGPT(cfg)
model.load_state_dict({k.removeprefix("base."):v for k,v in torch.load(checkpoint,map_location="cpu",weights_only=True)["model"].items()})
model.eval().to(device)
vocab=json.loads(next((repo/"archive/project/experiments").glob("P100_*/manifests/vocabulary.json")).read_bytes())
g01=repo/"experiments/GPU_RECON_4090"
source=g01/"baselines/g01-full-generation"
roster={r["structure_group"]:r for r in json.loads((g01/"datasets/D_dev.local.json").read_bytes())}
systems=("triclinic","monoclinic","orthorhombic","tetragonal","trigonal","hexagonal","cubic")

def embed_prefix(ids):
    return model.drop(model.tok_emb(ids) + model.pos_emb[:,:ids.shape[1],:] +
                      model.type_emb(torch.ones_like(ids)))

def hidden(prefix, condition, mode):
    code=torch.zeros((len(prefix),1),dtype=torch.long,device=device)
    if mode=="property":
        ctx=model.prop_nn(condition.unsqueeze(1))+model.type_emb(code)
        blocks=model.blocks_1
    else:
        ctx=model.sym_nn(condition).unsqueeze(1)+model.type_emb(code+2)
        blocks=model.blocks_2
    state=torch.cat((ctx,prefix),dim=1)
    for block in blocks:
        state,_=block(state)
    return state

def logits(p,s):
    return model.head(model.ln_f(model.linear(torch.cat((p,s),dim=-1))))[:,1:,:]

def bench(function):
    if device.type=="cuda":
        torch.cuda.synchronize()
    tick=perf_counter()
    function()
    if device.type=="cuda":
        torch.cuda.synchronize()
    return perf_counter()-tick

def grid(prefix, energy, sym_idx):
    nprop, nsym = 4, 4
    props=torch.tensor([[energy+0.15*i] for i in range(nprop)],dtype=torch.float32,device=device)
    syms=torch.eye(7,dtype=torch.float32,device=device)[[(sym_idx+i)%7 for i in range(nsym)]]
    both=prefix.expand(nprop*nsym,-1,-1).contiguous()
    def direct():
        a=hidden(both,props.repeat_interleave(nsym,0),"property")
        b=hidden(both,syms.repeat(nprop,1),"symmetry")
        return logits(a,b)
    def reusable():
        a=hidden(prefix.expand(nprop,-1,-1).contiguous(),props,"property")
        b=hidden(prefix.expand(nsym,-1,-1).contiguous(),syms,"symmetry")
        return logits(a.repeat_interleave(nsym,0),b.repeat(nprop,1,1))
    expected=direct()
    actual=reusable()
    readings=[[],[]]
    funcs=(direct,reusable)
    for i in range(4):
        for j in (i%2, (i+1)%2):
            readings[j].append(bench(funcs[j]))
    return dict(properties=nprop,symmetries=nsym,uncached_branch_items=2*nprop*nsym,
                shared_branch_items=nprop+nsym,
                max_abs_logits_delta=float((expected-actual).abs().max()),
                dense_batch_p50_s=median(readings[0]),reuse_batch_p50_s=median(readings[1]))


rows=[]
grid_rows=[]
with torch.inference_mode():
    for pool in sorted(source.glob("pool_*.json")):
        data=json.loads(pool.read_bytes())
        job=next(item for item in data["requests"] if item["native_parse"])
        target=roster[job["target_id"]]
        condition=float(target["property"])
        sym_id=systems.index(target["phase"])
        tape=[vocab[">"]]+[vocab[token] for token in job["slices"].split()]
        actual_prefix=2+next(i for i,token in enumerate(target["raw"].split()) if token.isdecimal())
        widths=(actual_prefix,) if native_prefix_only else sorted(set((16,48,min(96,len(tape)))))
        for width in widths:
            ids=torch.tensor([tape[:width]],dtype=torch.long,device=device)
            token_embed=embed_prefix(ids)
            grid_rows.append(dict(case=job["request_id"],prefix=ids.shape[1],**grid(token_embed,condition,sym_id)))
            for varies in ("property","symmetry"):
                count=5
                ps=[torch.tensor([[condition+0.15*i if varies=="property" else condition]],dtype=torch.float32,device=device) for i in range(count)]
                ss=[torch.eye(7,dtype=torch.float32,device=device)[[(sym_id+i)%7 if varies=="symmetry" else sym_id]] for i in range(count)]
                def full_loop():
                    return [model(ids,prop=p,sym=s)[0] for p,s in zip(ps,ss)]
                def full_batch():
                    return model(ids.expand(count,-1).contiguous(),prop=torch.cat(ps),sym=torch.cat(ss))[0]
                def split_uncached():
                    return [logits(hidden(token_embed,p,"property"),hidden(token_embed,s,"symmetry")) for p,s in zip(ps,ss)]
                def split_reuse():
                    if varies=="property":
                        fixed=hidden(token_embed,ss[0],"symmetry")
                        return [logits(hidden(token_embed,p,"property"),fixed) for p in ps]
                    fixed=hidden(token_embed,ps[0],"property")
                    return [logits(fixed,hidden(token_embed,s,"symmetry")) for s in ss]
                def split_batch_reuse():
                    batched=token_embed.expand(count,-1,-1).contiguous()
                    if varies=="property":
                        fixed=hidden(token_embed,ss[0],"symmetry").expand(count,-1,-1)
                        return logits(hidden(batched,torch.cat(ps),"property"),fixed)
                    fixed=hidden(token_embed,ps[0],"property").expand(count,-1,-1)
                    return logits(fixed,hidden(batched,torch.cat(ss),"symmetry"))
                full=full_loop()
                shared=split_reuse()
                baseline_batched=full_batch()
                shared_batched=split_batch_reuse()
                delta=max(float((a-b).abs().max()) for a,b in zip(full,shared))
                batched_delta=float((torch.cat(full)-baseline_batched).abs().max())
                shared_batched_delta=float((baseline_batched-shared_batched).abs().max())
                times=[[],[],[],[]]
                tasks=(split_uncached,split_reuse,full_batch,split_batch_reuse)
                for repeat in range(4):
                    order=tuple(range(4))[repeat:]+tuple(range(4))[:repeat]
                    for i in order:
                        times[i].append(bench(tasks[i]))
                rows.append(dict(case=job["request_id"],target=target["structure_group"],prefix=len(ids[0]),
                                 varied_condition=varies,conditions=count,uncached_branch_calls=2*count,cached_branch_calls=count+1,
                                 max_abs_logits_delta=delta,dense_batch_max_abs_logits_delta=batched_delta,
                                 cache_batched_max_abs_logits_delta=shared_batched_delta,
                                 split_no_cache_p50_s=median(times[0]),reuse_p50_s=median(times[1]),
                                 dense_batch_p50_s=median(times[2]),reuse_batch_p50_s=median(times[3])))
with (out/"branch_prefill_proof.csv").open("w") as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
with (out/"condition_grid.csv").open("w") as f:
    w=csv.DictWriter(f,fieldnames=list(grid_rows[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(grid_rows)
(out/"scope.json").write_text(json.dumps(dict(checkpoint=checkpoint.name,sha256=hashes[checkpoint.name],
    device=str(device),torch=torch.__version__,threads=torch.get_num_threads(),prefix_groups=len(rows),
    runtime_scope="forced identical token prefix prefill only; no continuation, C2 sampling, or end-to-end speed claim"),indent=2)+"\n")
