"""Measure interference between real resident MatterGPT and OAM-S model calls."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from time import perf_counter

import torch
from nequip.integrations.ase import NequIPCalculator
from pymatgen.core import Structure
from pymatgen.io.ase import AseAtomsAdaptor

p=argparse.ArgumentParser()
for name in ("upstream","weights","vocab","roster","structures","force_model","out"):
    p.add_argument(name,type=Path)
a=p.parse_args()
torch.set_num_threads(1)
torch.set_num_interop_threads(1)
device=torch.device("cuda")
def synchronize():
    torch.cuda.synchronize()

path=a.upstream/"MatterGPT/1_train_generate/model.py"
assert hashlib.sha256(path.read_bytes()).hexdigest()=="706e9651c0bf704d001d508593deec5cb0b85416605f2553738e3bf7745464cc"
spec=importlib.util.spec_from_file_location("mattergpt_frozen",path)
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
config=mod.MatterGPTConfig(vocab_size=183,block_size=415,n_layer=8,n_head=8,n_embd=512,sym_dim=7,num_props=1)
expected={name:sha for sha,name in (line.split() for line in (a.weights/"SHA256SUMS").read_text().splitlines())}
w=a.weights/"mattergpt-p115-mle-seed9301-step2000.pt"
assert hashlib.sha256(w.read_bytes()).hexdigest()==expected[w.name]
checkpoint=torch.load(w,map_location="cpu",weights_only=True)
def load_gen():
    torch.set_default_dtype(torch.float32)
    model=mod.MatterGPT(config)
    model.load_state_dict({name.removeprefix("base."):t for name,t in checkpoint["model"].items()},strict=True)
    return model.eval().to(device=device,dtype=torch.float32)

def load_force():
    return NequIPCalculator.from_compiled_model(a.force_model,device=device,chemical_species_to_atom_type_map=True)

vocab=json.loads(a.vocab.read_bytes())
roster=json.loads(a.roster.read_bytes())
sample=roster[0]
vocab_itos=vocab
if not isinstance(vocab,list):
    if "vocab" in vocab:
        vocab=vocab["vocab"]
    elif "stoi" in vocab:
        vocab=vocab["stoi"]
table=vocab if isinstance(vocab,dict) else {token:i for i,token in enumerate(vocab)}
items=sample["raw"].split()
system_order=("triclinic","monoclinic","orthorhombic","tetragonal","trigonal","hexagonal","cubic")
idx=torch.tensor([[table[">"]]+[table[x] for x in items[:98]]]*8,device=device,dtype=torch.long)
property_value=torch.full((8,1),sample["property"],device=device,dtype=torch.float32)
sym=torch.eye(7,device=device,dtype=torch.float32)[[system_order.index(sample["phase"])]*8]
force_inputs=[AseAtomsAdaptor.get_atoms(Structure.from_dict(json.loads(x.read_bytes())))
              for x in sorted(a.structures.glob("pool_*/draw-*/before_relax.json"))[:8]]

# The forward type matches generation. Force input is an immutable ASE-neighbor graph.
def forward(gen):
    with torch.inference_mode():
        return gen(idx,sym=sym,prop=property_value)
calc=load_force()
graphs=[calc.atoms_to_data(atoms) for atoms in force_inputs]
gen=load_gen()
for _ in range(4):
    forward(gen)
    for graph in graphs:
        calc.call_model(dict(graph))
synchronize()

def gen_task(model,stream,count):
    with torch.cuda.stream(stream):
        f,g=torch.cuda.Event(enable_timing=True),torch.cuda.Event(enable_timing=True)
        f.record()
        for _ in range(count):
            forward(model)
        g.record()
    return f,g

def force_task(calc,stream,count):
    with torch.cuda.stream(stream):
        f,g=torch.cuda.Event(enable_timing=True),torch.cuda.Event(enable_timing=True)
        f.record()
        for i in range(count):
            calc.call_model(dict(graphs[i%len(graphs)]))
        g.record()
    return f,g

rows=[]
n=32
for mode in ("resident_serial","round_robin_4","streams_concurrent","phased_reload"):
    for rep in range(3):
        synchronize()
        torch.cuda.reset_peak_memory_stats()
        t=perf_counter()
        cuda_gen=[]
        cuda_force=[]
        if mode=="resident_serial":
            default=torch.cuda.current_stream()
            cuda_gen.append(gen_task(gen,default,n))
            cuda_force.append(force_task(calc,default,n))
        elif mode=="round_robin_4":
            default=torch.cuda.current_stream()
            for j in range(n//4):
                cuda_gen.append(gen_task(gen,default,4))
                cuda_force.append(force_task(calc,default,4))
        elif mode=="streams_concurrent":
            s1,s2=torch.cuda.Stream(),torch.cuda.Stream()
            with ThreadPoolExecutor(max_workers=2) as jobs:
                one=jobs.submit(gen_task,gen,s1,n)
                two=jobs.submit(force_task,calc,s2,n)
                cuda_gen.append(one.result())
                cuda_force.append(two.result())
        else:
            # Drop persistent models between stages to measure repeated import/setup.
            gen=calc=None
            synchronize()
            current=torch.cuda.current_stream()
            gen=load_gen()
            cuda_gen.append(gen_task(gen,current,n))
            synchronize()
            gen=None
            calc=load_force()
            cuda_force.append(force_task(calc,current,n))
            synchronize()
        synchronize()
        rows.append(dict(mode=mode,repeat=rep,generate_calls=n,force_calls=n,process_wall_s=perf_counter()-t,
                         gen_device_span_s=sum(start.elapsed_time(end)/1000 for start,end in cuda_gen),
                         force_device_span_s=sum(start.elapsed_time(end)/1000 for start,end in cuda_force),
                         torch_peak_bytes=torch.cuda.max_memory_allocated()))
with a.out.open("w") as stream:
    writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
