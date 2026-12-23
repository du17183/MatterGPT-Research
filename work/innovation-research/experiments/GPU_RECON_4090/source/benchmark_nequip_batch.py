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
p.add_argument("--native-only",action="store_true")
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

raw_rows=[]
parity=[]
bench=[]
runs=[]
lane_rows=[]
step_rows=[]
def dump(name,rows):
    if not rows:
        return
    with (a.out/name).open("w") as fp:
        writer=csv.DictWriter(fp,fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
        writer.writeheader()
        writer.writerows(rows)

def run_native_fire():
    n=min(32,len(inputs))
    for autobatch in (False,True):
        torch.cuda.reset_peak_memory_stats()
        t=perf_counter()
        name=f"torchsim_cell_fire_auto_{autobatch}"
        try:
            convergence=generate_force_convergence_fn(force_tol=.2,include_cell_forces=True)
            end=ts.optimize(starts[:n],calc,optimizer=Optimizer.fire,init_kwargs={"cell_filter":CellFilter.frechet},max_steps=100,steps_between_swaps=5,
                            autobatcher=autobatch,convergence_fn=convergence)
            synchronize()
            tof=float(perf_counter()-t)
            convergence_mask=convergence(end,None).tolist()
            from torch_sim.io import state_to_atoms
            dest=a.out/"cifs"/name
            dest.mkdir(parents=True,exist_ok=True)
            converted=state_to_atoms(end)
            assert len(converted)==n
            for (case,initial),final in zip(inputs[:n],converted,strict=True):
                assert np.array_equal(initial.numbers,final.numbers)
                write_ase(dest/(case+".traj"),final)
            runs.append(dict(mode=name,requests=n,wall_s=tof,converged=sum(convergence_mask),
                             criterion="TorchSim FIRE force and cell force",peak_bytes=torch.cuda.max_memory_allocated()))
            (a.out/(name+".json")).write_text(json.dumps(dict(converged=convergence_mask,
                    force_max=ts.system_wise_max_force(end).tolist(),cell_forces=end.cell_forces.norm(dim=2).amax(1).tolist()))+"\n")
        except (AttributeError, RuntimeError, ValueError, NeighborOverflowError) as exc:
            runs.append(dict(mode=name,requests=n,wall_s=perf_counter()-t,outcome=repr(exc)))
        dump("optimizer_runs.csv",runs)


if a.native_only:
    run_native_fire()
    raise SystemExit(0)

# Identical, spatially coincident coordinates in two independent graphs.
calc.transforms[-1]=GraphAudit()
both=calc(state([starts[0],starts[0]]))
one=calc(state([starts[0]]))
calc(state([starts[0],starts[0]]))
assert check["cross"]==0 and check["edges_per_system"]==[check["edges"]//2]*2
isolation=dict(check,force_repeat_max=float((both["forces"]-one["forces"].repeat(2,1)).abs().max()),
               energy_repeat_max=float((both["energy"]-one["energy"].repeat(2)).abs().max()))
(a.out/"graph_isolation.json").write_text(json.dumps(isolation,indent=2)+"\n")
for i,atoms in enumerate(starts):
    calc(state([atoms]))
    raw_rows.append(dict(case=inputs[i][0],atoms=len(atoms),edges=check["edges"]))
calc.transforms[-1]=original
dump("graph_sizes.csv",raw_rows)

# A short repeated benchmark may reuse exact structures to reach 64 lanes.
# All full optimization batches below use distinct requests from the captured roster.
points=[starts[i % len(starts)] for i in range(64)]
refs=[calc(state([atoms])) for atoms in starts]
for n in (1,2,4,8,16,32,64):
    resident=state(points[:n])
    batch=calc(resident)
    for prop in ("energy","forces","stress"):
        reference=torch.cat([refs[i%len(starts)][prop] for i in range(n)],0)
        parity.append(dict(n=n,property=prop,max_abs=float(abs(batch[prop]-reference).max()),unique=min(n,len(starts))))
    for mode in ("singleton_resident","batch_resident","batch_fresh_h2d"):
        singleton=[state([atoms]) for atoms in points[:n]]
        for repeat in range(5):
            synchronize()
            torch.cuda.reset_peak_memory_stats()
            t=perf_counter()
            begin,end=torch.cuda.Event(enable_timing=True),torch.cuda.Event(enable_timing=True)
            begin.record()
            if mode=="singleton_resident":
                for item in singleton:
                    calc(item)
            else:
                calc(resident if mode=="batch_resident" else state(points[:n]))
            end.record()
            synchronize()
            bench.append(dict(n=n,method=mode,rep=repeat,wall_s=perf_counter()-t,
                              device_span_s=begin.elapsed_time(end)/1000,peak_bytes=torch.cuda.max_memory_allocated(),
                              unique_inputs=min(n,len(starts))))
dump("force_parity.csv",parity)
dump("Batch_Size_Benchmark.csv",bench)

def get_cpu():
    if not hasattr(local,"calc"):
        local.calc=backend._load_calculator(str(a.cpu),"cpu")
    return local.calc

def single_reconstruct(item):
    case,initial=item
    c=get_cpu()
    # Use a thread-local CPU fallback rather than sharing mutable ASE calculator cache.
    atoms=initial.copy()
    elapsed=perf_counter()
    attempt=0
    try:
        with backend._collapse_guard(c,atoms):
            atoms.calc=c
            dyn=BFGS(backend._cell_filter(atoms),logfile=None)
            ok=dyn.run(fmax=.2,steps=100)
    except backend.CellCollapse:
        from ase.optimize import FIRE
        attempt=1
        atoms=initial.copy()
        try:
            with backend._collapse_guard(c,atoms):
                atoms.calc=c
                dyn=FIRE(backend._cell_filter(atoms),logfile=None,maxstep=.1)
                ok=dyn.run(fmax=.2,steps=200)
        except backend.CellCollapse:
            return dict(case=case,outcome="SECOND_COLLAPSE",retried=1,converged=False,wall_s=perf_counter()-elapsed),None
    reduced=backend._cell_filter(atoms)
    maximum=float(np.linalg.norm(reduced.get_forces(),axis=1).max())
    final=atoms.copy()
    return dict(case=case,outcome="FINISHED",steps=dyn.nsteps,converged=bool(ok),retried=attempt,
                fmax=maximum,energy_per_atom=atoms.get_potential_energy()/len(atoms),wall_s=perf_counter()-elapsed,
                volume=final.get_volume()),final

# compare complete optimizers using the same captured BFGS start and exercise refills
n=min(32,len(inputs))
for workers in (1,4):
    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(lambda _:get_cpu(),range(workers)))
        t=perf_counter()
        res=list(pool.map(single_reconstruct,inputs[:n]))
        wall=perf_counter()-t
    runs.append(dict(mode=f"cpu_bfgs_{workers}",requests=n,wall_s=wall,
                     converged=sum(x[0]["converged"] for x in res),fallback=sum(x[0]["retried"] for x in res)))
    for row,final in res:
        lane_rows.append(dict(mode=f"cpu_bfgs_{workers}",**row))
        if final is not None:
            dest=a.out/"cifs"/f"cpu_bfgs_{workers}"
            dest.mkdir(parents=True,exist_ok=True)
            write_ase(dest/(row["case"]+".traj"),final)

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
        ok=bool(self.opt.gradient_converged(gradient))
        if ok or self.count==100:
            final=self.atoms.copy()
            self.done=True
            self.finished=(dict(case=inputs[self.i][0],steps=self.count,converged=ok,retried=0,outcome="FINISHED",
                                fmax=float(np.linalg.norm(gradient.reshape(-1,3),axis=1).max()),
                                energy_per_atom=energy/len(self.atoms),volume=final.get_volume()),final)
            return
        self.opt.step()
        self.count+=1

def run(mode,slots):
    started=perf_counter()
    remaining=list(range(n))
    if mode=="bucket_refill":
        remaining.sort(key=lambda i:(raw_rows[i]["atoms"]//4,raw_rows[i]["edges"]//128,i))
    live=[]
    completed=[]
    iteration=0
    synchronize()
    torch.cuda.reset_peak_memory_stats()
    while remaining or live:
        t=perf_counter()
        if not live or mode in ("fifo_refill","bucket_refill"):
            while remaining and len(live)<slots:
                i=remaining[0]
                if mode=="bucket_refill" and live and sum(len(l.atoms) for l in live)+len(starts[i])>a.atom_cap:
                    break
                live.append(Lane(remaining.pop(0)))
        for lane in live:
            if not lane.done and not lane.guard():
                lane.done=True
                lane.finished=single_reconstruct(inputs[lane.i])
                lane.finished[0]["retried"] += 1
                lane.atoms=starts[lane.i].copy()  # Inactive masked slots may be marked, but cannot retain collapsed geometry.
        actual=[l for l in live if mode=="fixed_masked" or not l.done]
        if not actual:
            completed.extend(live)
            live=[]
            continue
        scheduling=perf_counter()-t
        t=perf_counter()
        data=state([l.atoms for l in actual])
        synchronize()
        pack=perf_counter()-t
        t=perf_counter()
        result=calc(data)
        synchronize()
        evaluate=perf_counter()-t
        t=perf_counter()
        energy=result["energy"].cpu().numpy()
        force=result["forces"].cpu().numpy()
        stress=result["stress"].cpu().numpy()
        convert=perf_counter()-t
        t=perf_counter()
        offset=0
        for j,lane in enumerate(actual):
            length=len(lane.atoms)
            if not lane.done:
                lane.receive(energy[j],force[offset:offset+length],stress[j])
            offset+=length
        host=perf_counter()-t
        step_rows.append(dict(mode=mode,slots=slots,iteration=iteration,evaluated=len(actual),
                              atoms=offset,done_after=sum(l.done for l in actual),host_scheduling_s=scheduling,
                              h2d_pack_s=pack,force_eval_s=evaluate,d2h_s=convert,ase_update_s=host,
                              live_pending=len(remaining),gpu_peak_bytes=torch.cuda.max_memory_allocated()))
        iteration+=1
        if mode=="fixed_masked":
            if all(l.done for l in live):
                completed.extend(live)
                live=[]
        else:
            completed.extend(l for l in live if l.done)
            live=[l for l in live if not l.done]
    return completed,perf_counter()-started,torch.cuda.max_memory_allocated()

for mode,slots in (("gpu_single",1),("fixed_masked",8),("compact",8),("fifo_refill",8),("bucket_refill",8),
                   ("fixed_masked",16),("bucket_refill",16)):
    data,wall,peak=run(mode,slots)
    label=f"{mode}_{slots}"
    for lane in sorted(data,key=lambda x:x.i):
        receipt,final=lane.finished
        lane_rows.append(dict(mode=label,**receipt))
        if final is not None:
            dest=a.out/"cifs"/label
            dest.mkdir(parents=True,exist_ok=True)
            write_ase(dest/(receipt["case"]+".traj"),final)
    runs.append(dict(mode=label,requests=n,wall_s=wall,peak_bytes=peak,
                     converged=sum(l.finished[0]["converged"] for l in data),
                     fallback=sum(l.finished[0]["retried"] for l in data)))
    dump("optimizer_runs.csv",runs)
    dump("optimizer_lanes.csv",lane_rows)
    dump("scheduling_steps.csv",step_rows)
    print(runs[-1],flush=True)

run_native_fire()

(a.out/"neighbor_capacity_retries.json").write_text(json.dumps(neighbor_retry,indent=2)+"\n")
