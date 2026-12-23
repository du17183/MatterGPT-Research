"""Apply Packwood's official ASE optimizer on a frozen P96 development panel."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys
from time import perf_counter

from ase import __version__ as ase_version
from ase.io import read, write
from ase.optimize import BFGS, FIRE
from ase.optimize.precon import Exp, PreconLBFGS
import numpy as np
from pymatgen.analysis.structure_matcher import StructureMatcher
from pymatgen.io.ase import AseAtomsAdaptor
import torch

p=argparse.ArgumentParser()
for key in ("upstream","structures","weights","out"):
    p.add_argument(key,type=Path)
p.add_argument("--lbfgs-maxstep",type=float)
a=p.parse_args()
sys.path.insert(0,str(a.upstream/"src"))
from slices import relax_backends

class CommonStopPreconLBFGS(PreconLBFGS):
    """Match the frozen BFGS convergence norm on ExpCellFilter."""
    def gradient_converged(self, gradient):
        return self.optimizable.converged(gradient,self.fmax)

def make_optimizer(name,target):
    if name=="frozen_BFGS":
        return BFGS(target,logfile=None)
    precon=Exp() if name=="Packwood_Exp_LBFGS" else None
    return CommonStopPreconLBFGS(target,precon=precon,maxstep=a.lbfgs_maxstep,logfile=None)

torch.set_num_threads(1)
torch.set_num_interop_threads(1)
a.out.mkdir(parents=True,exist_ok=False)
paths=[]
for group, size in enumerate((1,3,4,4)):
    pool=sorted(a.structures.glob(f"pool_{group:03d}__*.traj"))
    assert len(pool)>=size
    paths.extend(pool[i] for i in np.linspace(0,len(pool)-1,num=size,dtype=int))
methods=("frozen_BFGS","plain_LBFGS_Armijo","Packwood_Exp_LBFGS")
cases={path.stem:read(path) for path in paths}
weights_hash=hashlib.sha256(a.weights.read_bytes()).hexdigest()
assert weights_hash=="19ace91e7fc1a2eaf457628db25b32935948b5fe29ea28f516e81bf531660c0b"
receipt=dict(ase=ase_version,torch=torch.__version__,device="cpu",blas_threads=1,force_weights_sha256=weights_hash,
             fmax=.2,primary_max_steps=100,guard_fallback_max_steps=200,methods=methods,
             bfgs_maxstep=.2,lbfgs_maxstep=a.lbfgs_maxstep or .04,
             cases=[dict(name=p.stem,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),atoms=len(cases[p.stem]))
                    for p in paths])
(a.out/"panel.json").write_text(json.dumps(receipt,indent=2)+"\n")
calc=relax_backends._load_calculator(str(a.weights),"cpu")
relax_backends._self_test(calc)
calc.reset()
original=calc.calculate

def run(initial,method):
    observations=0
    def count(*args,**kwargs):
        nonlocal observations
        observations+=1
        return original(*args,**kwargs)
    calc.reset()
    calc.calculate=count
    atoms=initial.copy()
    atoms.calc=calc
    fallback=False
    primary=0
    opt=None
    t=perf_counter()
    try:
        with relax_backends._collapse_guard(calc,atoms):
            opt=make_optimizer(method,relax_backends._cell_filter(atoms))
            converged=opt.run(fmax=.2,steps=100)
            primary=opt.nsteps
    except relax_backends.CellCollapse:
        primary=opt.nsteps if opt is not None else 0
        fallback=True
        atoms=initial.copy()
        atoms.calc=calc
        try:
            with relax_backends._collapse_guard(calc,atoms):
                opt=FIRE(relax_backends._cell_filter(atoms),logfile=None,maxstep=.1)
                converged=opt.run(fmax=.2,steps=200)
        except (relax_backends.CellCollapse,RuntimeError,ValueError,ArithmeticError) as exc:
            return dict(seconds=perf_counter()-t,force_calls=observations,converged=False,
                        fallback=True,error=repr(exc)),None
        finally:
            calc.calculate=original
    except (RuntimeError,ValueError,ArithmeticError) as exc:
        return dict(seconds=perf_counter()-t,force_calls=observations,converged=False,
                    fallback=fallback,error=repr(exc)),None
    finally:
        calc.calculate=original
    # Convergence was obtained from the same filter's generalized force norm.
    forces=opt.optimizable.get_gradient()
    fmax=float(np.linalg.norm(forces.reshape(-1,3),axis=1).max())
    energy=float(atoms.get_potential_energy()/len(atoms))
    return dict(seconds=perf_counter()-t,force_calls=observations,converged=bool(converged),
                fallback=fallback,primary_steps=primary,fallback_steps=opt.nsteps if fallback else 0,
                fmax=fmax,energy_eV_atom=energy,volume_A3=float(atoms.get_volume())),atoms.copy()

rows=[]
matcher=StructureMatcher(ltol=.2,stol=.3,angle_tol=5)
for order,(name,initial) in enumerate(cases.items()):
    start=order%len(methods)
    sequence=methods[start:]+methods[:start]
    group={}
    for method in sequence:
        values,final=run(initial,method)
        group[method]=(values,final)
        if final is not None:
            write(a.out/(name+"__"+method+".traj"),final)
    reference=group["frozen_BFGS"][1]
    reference=AseAtomsAdaptor.get_structure(reference) if reference is not None else None
    for method,(values,final) in group.items():
        matched=None
        if reference is not None and final is not None:
            target=AseAtomsAdaptor.get_structure(final)
            matched=bool(matcher.fit(reference,target) and matcher.fit(target,reference))
        row=dict(case=name,atoms=len(initial),method=method,match_frozen_BFGS=matched,**values)
        rows.append(row)
        print(json.dumps(row),flush=True)
    with (a.out/"results.csv").open("w") as stream:
        out=csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator="\n")
        out.writeheader()
        out.writerows(rows)
