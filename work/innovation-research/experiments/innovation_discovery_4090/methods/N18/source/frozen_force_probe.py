"""Single-system energy/force/stress parity before TorchSim batching."""
import csv
from pathlib import Path
import sys
from time import perf_counter
from ase.io import read
from nequip.integrations.ase import NequIPCalculator
import numpy as np
import torch

cpu_path,gpu_path,exp,out=map(Path,sys.argv[1:])
files=sorted((exp/"baselines/p96").glob("draw-*/p96/structures/*.cif"))
assert len(files)==8
torch.set_num_threads(1)
torch.set_float32_matmul_precision("highest")
calc_cpu=NequIPCalculator.from_compiled_model(cpu_path,device="cpu",chemical_species_to_atom_type_map=True)
calc_gpu=NequIPCalculator.from_compiled_model(gpu_path,device="cuda",chemical_species_to_atom_type_map=True)
def evaluate(calc, atoms, gpu):
    if gpu:
        torch.cuda.synchronize()
    t=perf_counter()
    calc.calculate(atoms,properties=["energy","forces","stress"])
    if gpu:
        torch.cuda.synchronize()
    return calc.results.copy(),perf_counter()-t
atoms0=read(files[0])
evaluate(calc_cpu,atoms0,False)
evaluate(calc_gpu,atoms0,True)
records=[]
for p in files:
    atoms=read(p)
    for repeat in range(4):
        if repeat%2:
            b,tb=evaluate(calc_gpu,atoms,True)
            a,ta=evaluate(calc_cpu,atoms,False)
        else:
            a,ta=evaluate(calc_cpu,atoms,False)
            b,tb=evaluate(calc_gpu,atoms,True)
        records.append(dict(candidate=p.parents[2].name,repeat=repeat,atoms=len(atoms),cpu_seconds=ta,gpu_seconds=tb,
                            delta_energy_per_atom=float(abs(a["energy"]-b["energy"])/len(atoms)),
                            delta_force_max=float(np.max(abs(a["forces"]-b["forces"]))),
                            delta_stress_max=float(np.max(abs(a["stress"]-b["stress"])))))
with (out/"single_structure_force_parity.csv").open("w") as f:
    w=csv.DictWriter(f,list(records[0]))
    w.writeheader()
    w.writerows(records)
