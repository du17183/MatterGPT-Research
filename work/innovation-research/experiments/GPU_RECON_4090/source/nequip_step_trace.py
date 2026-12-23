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


@dataclass
class Lane:
    i: int

    def __post_init__(self):
        self.atoms=starts[self.i].copy()
        self.initial_limit=min(2.,.5*self.atoms.get_volume()/len(self.atoms))
        self.filter=backend._cell_filter(self.atoms)
        self.opt=BFGS(self.filter,logfile=None)
        self.opt.fmax=.2
        self.count=0
        self.done=False
        self.finished=None

    def guard(self):
        lengths=self.atoms.cell.lengths()
        return (self.atoms.get_volume()/len(self.atoms)>=self.initial_limit and
                lengths.max()<=20*lengths.min() and min(self.atoms.cell.angles())>=5)

    def receive(self,energy,force,stress):
        self.atoms.calc=SinglePointCalculator(self.atoms,energy=energy,free_energy=energy,forces=force,
                                              stress=stress.flat[[0,4,8,5,2,1]])
        gradient=self.opt.optimizable.get_gradient()
        ok=bool(self.opt.converged(gradient=gradient))
        if ok or self.count==100:
            final=self.atoms.copy()
            self.done=True
            self.finished=(dict(case=inputs[self.i][0],steps=self.count,converged=ok,retried=0,outcome="FINISHED",
                                fmax=float(np.linalg.norm(gradient.reshape(-1,3),axis=1).max()),
                                energy_per_atom=energy/len(self.atoms),volume=final.get_volume()),final)
            return
        self.opt.step(gradient)
        self.count+=1

ac=backend._load_calculator(str(a.gpu),"cuda")
for ordering in (False, True):
    for i in (0,1):
        lane=Lane(i)
        for step in range(16):
            atoms=lane.atoms
            if not lane.guard():
                print("COLLAPSE",ordering,i,step,atoms.cell.cellpar(),flush=True)
                break
            reference=atoms.copy()
            reference.calc=ac
            value0=reference.get_potential_energy()
            f=reference.get_forces()
            s=reference.get_stress(voigt=False)
            input_=atoms.copy()
            if ordering: input_.wrap()
            raw=calc(state([input_]))
            energy=raw["energy"].cpu().numpy()[0]
            ff=raw["forces"].cpu().numpy()
            ss=raw["stress"].cpu().numpy()[0]
            print(dict(wrapped=ordering,i=i,step=step,volume=atoms.get_volume(),gpu_energy=float(energy),
                       adiff=abs(energy-value0),fdiff=float(np.max(np.abs(f-ff))),sdiff=float(np.max(np.abs(s-ss))),
                       stress3_ase=s[0].tolist(),stress3_ts=ss[0].tolist(),pos=atoms.positions[0].tolist()),flush=True)
            lane.receive(energy,ff,ss)
            if lane.done: break
