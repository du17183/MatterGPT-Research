"""Compare independent BFGS force packing with native TorchSim FIRE."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from dataclasses import dataclass
import json
import importlib.util
from ase.io import read as read_ase, write as write_ase
from pathlib import Path
import sys
import threading
from time import perf_counter
from types import SimpleNamespace

from ase.calculators.singlepoint import SinglePointCalculator
from ase.optimize import BFGS
import numpy as np
import torch
from nequip.data import AtomicDataDict as Data, _nl
from nvalchemiops.neighbors.neighbor_utils import NeighborOverflowError
from nequip.integrations.torchsim import NequIPTorchSimCalc
from torch_sim.optimizers import Optimizer
from torch_sim.optimizers.cell_filters import CellFilter
from torch_sim.runners import generate_force_convergence_fn
import torch_sim as ts

p=argparse.ArgumentParser()
for name in ("upstream","data","out","cpu","gpu"):
    p.add_argument(name,type=Path)
p.add_argument("--cap",type=int,default=64)
p.add_argument("--atom-cap",type=int,default=192)
a=p.parse_args()
spec=importlib.util.spec_from_file_location("frozen_slices_relax",a.upstream/"src/slices/relax_backends.py")
backend=importlib.util.module_from_spec(spec)
spec.loader.exec_module(backend)

torch.set_num_threads(1)
torch.set_num_interop_threads(1)
torch.backends.cuda.matmul.fp32_precision="ieee"
a.out.mkdir(parents=True,exist_ok=False)
device=torch.device("cuda")
local=threading.local()
src=sorted(a.data.glob("*.traj"))
assert len(src) >= 8, len(src)
src=src[:a.cap]
inputs=[(path.stem,read_ase(path)) for path in src]
starts=[atoms for _,atoms in inputs]

class Periodic(NequIPTorchSimCalc):
    def forward(self,state):
        pbc=state.pbc
        if pbc.ndim==2:
            if not torch.all(pbc==pbc[0]):
                raise ValueError("Mixed PBC flags")
            pbc=pbc[0]
        if hasattr(self,"system_idx") and not torch.equal(self.system_idx,state.system_idx):
            self.setup_from_system_idx(state.atomic_numbers,state.system_idx)
        view=SimpleNamespace(pbc=pbc,atomic_numbers=state.atomic_numbers,system_idx=state.system_idx,
                             positions=state.positions.contiguous(),row_vector_cell=state.row_vector_cell.contiguous())
        return super().forward(view)

# NequIP 0.17.1's wrapper invokes the official kernel with a default
# 80-neighbor buffer. Retry with more storage while keeping cutoff and edges.
# Scope the adapter to this process so installed packages stay untouched.
raw_cell_list=_nl._load_alchemiops_nl()
neighbor_retry={80:0,160:0,320:0}
def checked_cell_list(**kwargs):
    for cap in (80,160,320,640):
        try:
            return raw_cell_list(**kwargs,max_neighbors=cap)
        except NeighborOverflowError:
            if cap==640:
                raise
            neighbor_retry[cap]+=1
_nl._load_alchemiops_nl=lambda:checked_cell_list

calc=Periodic.from_compiled_model(a.gpu,device,chemical_species_to_atom_type_map=True)
check={}
original=calc.transforms[-1]

class GraphAudit(torch.nn.Module):
    def forward(self, graph):
        out=original(graph)
        edge=out[Data.EDGE_INDEX_KEY]
        owner=out[Data.BATCH_KEY].view(-1)
        cross=(owner[edge[0]]!=owner[edge[1]])
        check.update(edges=edge.shape[1], cross=int(cross.sum()),
                     groups=int(owner.max())+1, edges_per_system=owner[edge[0]].bincount().cpu().tolist())
        return out

def state(items):
    return ts.initialize_state(items,device,calc.dtype)

def synchronize():
    torch.cuda.synchronize()


import numpy as np
from collections import Counter
ac=backend._load_calculator(str(a.gpu),"cuda")
measure=[]
for i in range(8):
    atoms=starts[i].copy()
    atoms.calc=ac
    e=atoms.get_potential_energy()
    f=atoms.get_forces()
    s=atoms.get_stress(voigt=False)
    applied={}
    class GraphProbe(torch.nn.Module):
        def forward(self, graph):
            output=original(graph)
            edges=output[Data.EDGE_INDEX_KEY].mT.cpu().numpy()
            shifts=output[Data.EDGE_CELL_SHIFT_KEY].cpu().numpy().astype(int)
            applied["graph"]=Counter(map(tuple,np.column_stack((edges,shifts))))
            return output
    calc.transforms[-1]=GraphProbe()
    vals=calc(state([atoms]))
    ag=ac.atoms_to_data(atoms)
    edges=ag[Data.EDGE_INDEX_KEY].mT.cpu().numpy()
    shifts=ag[Data.EDGE_CELL_SHIFT_KEY].cpu().numpy().astype(int)
    reference=Counter(map(tuple,np.column_stack((edges,shifts))))
    g=applied["graph"]
    p1=state([atoms]); geometry=np.max(np.abs(p1.row_vector_cell[0].cpu().numpy()-atoms.cell.array))
    flags=atoms.copy()
    flags.wrap()
    vals_wrapped=calc(state([flags]))
    row=dict(case=inputs[i][0],n=len(atoms),energy_diff=float(abs(vals["energy"][0]-e)),force_diff=float(np.max(abs(vals["forces"].cpu().numpy()-f))),
             stress_diff=float(np.max(abs(vals["stress"][0].cpu().numpy()-s))),ase_edge=len(reference),torchsim_edge=len(g),
             ase_only=sum((reference-g).values()),torchsim_only=sum((g-reference).values()),
             cell_max_abs=float(geometry),wrapped_energy_diff=float(abs(vals_wrapped["energy"][0]-e)),
             wrapped_force_diff=float(np.max(abs(vals_wrapped["forces"].cpu().numpy()-f))))
    measure.append(row)
    print(row,flush=True)
with (a.out/"initial_ase_torchsim.csv").open("w") as stream:
    w=csv.DictWriter(stream,fieldnames=list(measure[0]))
    w.writeheader()
    w.writerows(measure)
