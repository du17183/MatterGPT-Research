"""Evaluate exact two-token completion on real frozen development prefixes."""
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from time import perf_counter
import numpy as np
import torch

repo,exp,up,w=[Path(i) for i in sys.argv[1:]]
arc=repo/"archive/project/experiments"
sys.path[:0]=[str(arc/"P30_constrained_curriculum/src"),str(up/"src"),str(repo/"archive/project/p15_20261122/src")]
from constraints import Grammar
from mask30 import Prefix,Masks
g=Grammar(json.loads(next(arc.glob("P100_*/manifests/vocabulary.json")).read_text()))
mask=Masks(g)
model_file=up/"MatterGPT/1_train_generate/model.py"
ml=importlib.util.spec_from_file_location("matter_future_probe",model_file)
m=importlib.util.module_from_spec(ml)
ml.loader.exec_module(m)
f=w/"mattergpt-p115-mle-seed9301-step2000.pt"
assert hashlib.sha256(f.read_bytes()).hexdigest()=="f3714a035ae043cdc678cd1d0579df5e3428f235eb08acc64dcdc170bb14d191"
torch.set_num_threads(1)
torch.set_float32_matmul_precision("highest")
d=torch.device("cuda")
state=torch.load(f,map_location="cpu",weights_only=True)
model=m.MatterGPT(m.MatterGPTConfig(vocab_size=183,block_size=415,n_layer=8,n_head=8,n_embd=512,sym_dim=7,num_props=1))
model.load_state_dict({k.removeprefix("base."):v for k,v in state["model"].items()},strict=True)
model.to(d).eval()
systems=("triclinic","monoclinic","orthorhombic","tetragonal","trigonal","hexagonal","cubic")
queue=json.loads((exp/"datasets/development_queue.local.json").read_text())
records=[]
for row in queue:
    words=row["raw"].split()[:-1]
    if any(w not in g.stoi for w in words) or len(words)>=414:
        continue
    s=Prefix(g)
    for word in words:
        s.append(word)
    if s.phase!="image":
        continue
    allowed=mask.allowed_ids(s,2)
    if not allowed:
        continue
    ids=[g.stoi[">"]]+[g.stoi[w] for w in words]
    prop=torch.tensor([[row["property"]]],device=d,dtype=torch.float32)
    sym=torch.eye(7,device=d)[[systems.index(row["phase"])]]
    t=perf_counter()
    with torch.inference_mode():
        before=model(torch.tensor([ids],device=d),prop=prop,sym=sym)[0][0,-1,:]
        p_before=torch.softmax(before[list(allowed)],-1).cpu().numpy().astype(np.float64)
        j=torch.tensor([ids+[tok] for tok in allowed],device=d)
        after=model(j,prop=prop.expand(len(j),-1),sym=sym.expand(len(j),-1))[0][:,-1,:]
        eos=torch.softmax(after,-1)[:,g.stoi["<"]].cpu().numpy().astype(np.float64)
    all_native=np.asarray([g.native(" ".join(words+[g.itos[i]])) for i in allowed],dtype=bool)
    # p_before is the same C2 conditional base for the three interventions.
    weights=p_before*eos
    topology=weights*all_native
    if topology.sum()==0:
        continue
    ordinary=weights/weights.sum()
    grounded=topology/topology.sum()
    local=p_before/p_before.sum()
    records.append(dict(case=row["structure_group"],composition=row["composition"],support=len(allowed),
                        native_paths=int(all_native.sum()),local_native_mass=float(local[all_native].sum()),
                        ordinary_conditional_native_mass=float(ordinary[all_native].sum()),
                        native_oracle_mass=float(grounded[all_native].sum()),
                        kl_native_target_from_local=float(np.sum(grounded[all_native]*np.log(grounded[all_native]/local[all_native]))),
                        full_model_rows=len(j)+1,wall_s=perf_counter()-t))
out=exp/"pilot/n10"
out.mkdir(exist_ok=True)
with (out/"finite_future_probe.csv").open("w") as h:
    writer=csv.DictWriter(h,list(records[0]))
    writer.writeheader()
    writer.writerows(records)
print(f"{len(records)} real suffixes. Restricted two-token paths, exact enumeration, geometry and open decoding untested.")
