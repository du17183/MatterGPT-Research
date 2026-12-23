"""Measure authenticated OAM-S in TorchSim on real development candidates."""
import csv
from types import SimpleNamespace
import json
import sys
from pathlib import Path
from time import perf_counter
import numpy as np
import torch
from ase.io import read
from nequip.integrations.torchsim import NequIPTorchSimCalc
import torch_sim as ts

model,e,root=map(Path,sys.argv[1:])
a=[read(x) for x in sorted((root/"baselines/p96").glob("draw-*/p96/structures/*.cif"))]
assert len(a)==8
torch.set_num_threads(1)
d=torch.device("cuda")
class PeriodicBatchCalculator(NequIPTorchSimCalc):
    def forward(self,state):
        # NequIP 0.17.1 expects a single common PBC vector; TorchSim 0.7
        # uses a [systems,3] flag matrix. All retained CIFs are periodic.
        if state.pbc.ndim==2:
            flags=state.pbc
            if not torch.all(flags==flags[0]):
                raise ValueError("This probe requires homogeneous periodic boundary flags")
            state=SimpleNamespace(pbc=flags[0],atomic_numbers=state.atomic_numbers,system_idx=state.system_idx,
                                  positions=state.positions.contiguous(),row_vector_cell=state.row_vector_cell.contiguous())
        return super().forward(state)

calc=PeriodicBatchCalculator.from_compiled_model(model,device=d,chemical_species_to_atom_type_map=True)
# We compare actual execution on identical coordinates, including neighbor list.
one=[ts.initialize_state(x,d,calc.dtype) for x in a]
batch=ts.initialize_state(a,d,calc.dtype)
ref=[calc(x) for x in one]
raw=calc(batch)
for k in sorted(raw):
    assert torch.isfinite(raw[k]).all(),k
err={}
for k in ("energy","forces","stress"):
    target=torch.cat([r[k] if k!="energy" else r[k].reshape(-1) for r in ref],dim=0)
    err[k]=float((target-raw[k]).abs().max())

def time_eval(batched):
    torch.cuda.synchronize()
    t=perf_counter()
    if batched:
        calc(batch)
    else:
        for x in one:
            calc(x)
    torch.cuda.synchronize()
    return perf_counter()-t

res=[]
for repeat in range(6):
    for mode in (False,True) if repeat%2==0 else (True,False):
        res.append(dict(repeat=repeat,batched=mode,crystals=len(a),wall_s=time_eval(mode),**{f"max_abs_{k}":v for k,v in err.items()}))

with (e/"torchsim_force_batch.csv").open("w") as f:
    w=csv.DictWriter(f,list(res[0]))
    w.writeheader()
    w.writerows(res)
print("TorchSim 8-crystal batch",err,flush=True)

from torch_sim.optimizers import Optimizer
times=[]
for mode in (False,True):
    torch.cuda.synchronize()
    begin=perf_counter()
    end=ts.optimize(a,calc,optimizer=Optimizer.fire,max_steps=12,steps_between_swaps=3,autobatcher=mode)
    torch.cuda.synchronize()
    result=calc(end)
    maxima=[]
    for i in range(len(a)):
        maxima.append(float(result["forces"][end.system_idx==i].norm(dim=-1).max()))
    times.append(dict(autobatch=mode,time_s=perf_counter()-begin,max_steps=12,
                      max_forces=maxima,energy=[float(v) for v in result["energy"]]))
(e/"torchsim_relax_probe.json").write_text(json.dumps(times,indent=2)+"\n")
