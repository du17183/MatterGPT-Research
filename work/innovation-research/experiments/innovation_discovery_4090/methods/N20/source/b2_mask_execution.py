"""Measure dense frozen C2 on fresh tapes with matched requests across batch sizes."""
from argparse import ArgumentParser
import ast
import csv
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from time import perf_counter, process_time
from pathlib import Path

import numpy as np
import torch

arg=ArgumentParser()
for name in ("repo","experiment","upstream","weights"):
    arg.add_argument(name,type=Path)
args=arg.parse_args()
repo, e, upstream, weights = args.repo, args.experiment, args.upstream, args.weights
archive=repo/"archive/project/experiments"
sys.path[:0]=[str(archive/"P30_constrained_curriculum/src"),str(upstream/"src"),str(repo/"archive/project/p15_20261122/src")]
from mask30 import Masks, Prefix
from constraints import Grammar
sys.path.insert(0,str(next(archive.glob("P107_*/src"))))
from kv_cache_compaction import SlotKV

def digest(file):
    return hashlib.file_digest(file.open("rb"),"sha256").hexdigest() if hasattr(hashlib,"file_digest") else hashlib.sha256(file.read_bytes()).hexdigest()

def method(file,name):
    return next(node for node in ast.parse(file.read_bytes()).body if getattr(node,"name",None)==name)

torch.set_num_threads(1)
torch.set_num_interop_threads(1)
torch.set_float32_matmul_precision("highest")
device=torch.device("cuda:0")
assert torch.cuda.is_available()
assert subprocess.check_output(["git","-C",upstream,"rev-parse","HEAD"],text=True).strip()=="94ef8e079b69c37138159805e3c701b8df87a5d7"
assert torch.__version__=="2.9.0+cu128"
gfile=next(archive.glob("P100_*/manifests/vocabulary.json"))
mfile=upstream/"MatterGPT/1_train_generate/model.py"
assert digest(gfile)=="55027afe9651cf41aa0736e58649a942cd8147cde0ebe054c00b05650a281001"
assert digest(mfile)=="706e9651c0bf704d001d508593deec5cb0b85416605f2553738e3bf7745464cc"
vocab=json.loads(gfile.read_bytes())
grammar=Grammar(vocab)
model_spec=importlib.util.spec_from_file_location("frozen_innovation_mattergpt",mfile)
module=importlib.util.module_from_spec(model_spec)
model_spec.loader.exec_module(module)
functions=[method(repo/"archive/project/p15_20261122/src/infer.py","filtered"),
           method(next(archive.glob("P107_*/src/benchmark.py")),"draw")]
scope=dict(torch=torch,softmax=torch.softmax,hashlib=hashlib)
exec(compile(ast.Module(body=functions,type_ignores=[]),"frozen_sampling_functions","exec"),scope)
kw=dict(vocab_size=183,block_size=415,n_layer=8,n_head=8,n_embd=512,sym_dim=7,num_props=1)
checks={name:sha for sha,name in (line.split() for line in (weights/"SHA256SUMS").read_text().splitlines())}
models=[]
for seed in (9301,9302,9303):
    w=weights/f"mattergpt-p115-mle-seed{seed}-step2000.pt"
    assert digest(w)==checks[w.name]
    checkpoint=torch.load(w,map_location="cpu",weights_only=True)
    assert (checkpoint["seed"],checkpoint["arm"],checkpoint["step"])==(seed,"MLE",2000)
    model=module.MatterGPT(module.MatterGPTConfig(**kw))
    model.load_state_dict({k.removeprefix("base."):v for k,v in checkpoint["model"].items()},strict=True)
    models.append(dict(seed=seed,parameters=sum(p.numel() for p in model.parameters()),
                       parameter_bytes=sum(p.numel()*p.element_size() for p in model.parameters()),
                       sha256=checks[w.name],load="STRICT",torch=torch.__version__,cuda_build=torch.version.cuda,
                       gpu=torch.cuda.get_device_name(device),vram_bytes=torch.cuda.get_device_properties(device).total_memory))
    if seed==9301:
        run_model=model.eval().to(device)
    del model,checkpoint

def dump_csv(path, rows):
    with path.open("w") as fp:
        w=csv.DictWriter(fp,list(rows[0]))
        w.writeheader()
        w.writerows(rows)

out=e/"pilot/n20"
out.mkdir(exist_ok=True)
queue=json.loads((e/"datasets/development_queue.local.json").read_text())
systems=("triclinic","monoclinic","orthorhombic","tetragonal","trigonal","hexagonal","cubic")
masks=Masks(grammar)
gsize=len(vocab)
tapes=np.random.default_rng(4469301).random((16,416))
tape_shas=[hashlib.sha256(t.astype("<f8").tobytes()).hexdigest() for t in tapes]

def run(batch, target, repeat, cached_masks):
    words=target["raw"].split()
    first_num=next(i for i,t in enumerate(words) if re.fullmatch(r"\d+",t))
    prompt=[vocab[i] for i in words[:first_num]]+[vocab["0"]]
    sequences=[[vocab[">"]] for _ in range(batch)]
    states=[Prefix(grammar) for _ in sequences]
    for state, seq in zip(states,sequences):
        for token in prompt:
            if token not in masks.allowed_ids(state,415-len(seq)+1):
                raise ValueError(f"Invalid eligible prompt for {target['structure_group']}")
            state.append(grammar.itos[token])
            seq.append(token)
        assert state.phase=="second"
    prop=torch.tensor([[target["property"]]],device=device,dtype=torch.float32)
    sym=torch.eye(7,device=device)[[systems.index(target["phase"].lower())]]
    result=[dict(draw=i,seed=9301,request_id=f"P446-{target['structure_group']}-{i}",
                 target_id=target["structure_group"],target_composition=target["composition"],
                 condition={"formation_energy_per_atom":target["property"]},reconstruction_seed=4469301+i,
                 tape_sha=tape_shas[i],forward=0,status="LENGTH_LIMIT") for i in range(batch)]
    eos=vocab["<"]
    active=list(range(batch))
    slots=SlotKV(run_model,max(batch,20))
    hot_mask_cache={}
    with torch.inference_mode():
        slots.prefill(active,prop.expand(batch,-1),sym.expand(batch,-1))
        for position in range(len(sequences[0])-1):
            token=torch.tensor([[row[position]] for row in sequences],device=device)
            slots.decode(active,[position]*batch,token)
    elapsed_mask=0.
    elapsed_host_sync=0.
    events=[]
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    wall, cpu=perf_counter(),process_time()
    with torch.inference_mode():
        while active and len(sequences[active[0]])<=415:
            length=len(sequences[active[0]])
            sync=perf_counter()
            inputs=torch.tensor([[sequences[i][-1]] for i in active],device=device,dtype=torch.long)
            elapsed_host_sync+=perf_counter()-sync
            begin,end=torch.cuda.Event(enable_timing=True),torch.cuda.Event(enable_timing=True)
            begin.record()
            logits=slots.decode(active,[length-1]*len(active),inputs)[:,-1,:]
            end.record()
            events.append((begin,end))
            tick=perf_counter()
            legal=[masks.allowed_ids(states[i],415-length+1) for i in active]
            for i in active:
                result[i]["forward"]+=1
            if cached_masks:
                device_rows=[]
                for allowed in legal:
                    ids=tuple(allowed) if allowed else (eos,)
                    if ids not in hot_mask_cache:
                        row=torch.zeros(gsize,dtype=torch.bool,device=device)
                        row[list(ids)]=True
                        hot_mask_cache[ids]=row
                    device_rows.append(hot_mask_cache[ids])
                valid=torch.stack(device_rows)
            else:
                cpu_rows=torch.zeros((len(active),gsize),dtype=torch.bool,device="cpu")
                for j,allowed in enumerate(legal):
                    cpu_rows[j,list(allowed) if allowed else [eos]]=True
                valid=cpu_rows.to(device)
            z=logits.masked_fill(~valid,-torch.inf)
            elapsed_mask+=perf_counter()-tick
            prob=scope["filtered"](z/.9,50,.9)
            indices=scope["draw"](torch.softmax(prob,dim=-1),
                torch.tensor(tapes[active,length-1],device=device,dtype=torch.float64))
            sync=perf_counter()
            inds=indices.tolist()
            elapsed_host_sync+=perf_counter()-sync
            continued=[]
            for row,i in enumerate(active):
                if not legal[row]:
                    result[i]["status"]="DEAD_END"
                elif inds[row]==eos:
                    result[i]["status"]="EOS"
                else:
                    assert inds[row] in legal[row]
                    states[i].append(grammar.itos[inds[row]])
                    sequences[i].append(inds[row])
                    continued.append(i)
            active=continued
    torch.cuda.synchronize()
    ve=perf_counter()-wall
    cpu=process_time()-cpu
    peak=torch.cuda.max_memory_allocated()
    for row,seq in zip(result,sequences):
        row["slices"]=" ".join(grammar.itos[i] for i in seq[1:])
        row["native_parse"]=bool(grammar.native(row["slices"]))
        row["tokens"]=len(seq)-1
    attempted=sum(i["forward"] for i in result)
    forward=sum(a.elapsed_time(b) for a,b in events)/1000
    return (dict(target=target["structure_group"],batch=batch,repeat=repeat,requests=batch,mask="device_cache" if cached_masks else "b2_cpu_mask",wall_s=ve,
                 cpu_core_s=cpu,forward_device_s=forward,c2_mask_host_dispatch_s=elapsed_mask,
                 input_copy_and_output_sync_host_s=elapsed_host_sync,kv_cache_bytes=slots.highest_bytes,peak_bytes=peak,
                 generated_steps=attempted,tokens_per_s=attempted/ve,requests_per_s=batch/ve,
                 eos=sum(i["status"]=="EOS" for i in result),
                 native=sum(i["native_parse"] for i in result),
                 min_length=min(i["tokens"] for i in result),max_length=max(i["tokens"] for i in result)),result)

target=next(x for x in queue if 4 <= x["atoms"] <= 8)
print(torch.__version__,torch.version.cuda,torch.cuda.get_device_name(device),target["structure_group"],flush=True)
warm,_=run(2,target,-1,False)
rows=[]
for batch in (1,4,8,16):
    for repeat in range(3):
        pair={}
        for cached in ((False,True) if repeat%2==0 else (True,False)):
            row,result=run(batch,target,repeat,cached)
            pair[cached]=[(r["status"],r["slices"]) for r in result]
            rows.append(row)
            print(row,flush=True)
        assert pair[False]==pair[True], "C2 token or terminal divergence"
dump_csv(out/"paired_b2_mask.csv",rows)
(out/"identity.json").write_text(json.dumps(dict(exact_pairs=len(rows)//2,request_pairs=sum(r["requests"] for r in rows)//2,
    scope="P107 B2 SlotKV and mask with homogeneous prompt workload; timed token loop, excludes cache prefill; no full pipeline acceleration"),indent=2)+"\n")
