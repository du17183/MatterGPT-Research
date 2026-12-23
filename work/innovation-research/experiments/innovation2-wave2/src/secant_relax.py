"""Same-potential BFGS comparison using a bounded force secant to choose alpha."""
from argparse import ArgumentParser
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from time import perf_counter

from ase.filters import ExpCellFilter
from ase.optimize import BFGS
import numpy as np
from pymatgen.analysis.structure_matcher import StructureMatcher
from pymatgen.core import Structure
from pymatgen.io.ase import AseAtomsAdaptor


def main():
    p=ArgumentParser()
    for name in ("upstream","weight","starts","out"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    a.out.mkdir(parents=True)
    sys.path.insert(0,str(a.upstream/"src"))
    os.environ.update(SLICES_DEVICE="cpu",SLICES_NEQUIP_MODEL_S=str(a.weight),HF_HUB_OFFLINE="1",
                      SLICES_MODEL_CACHE=str(a.out/"model_cache"))
    from slices.relax_backends import _collapse_guard,get_calculator,preoptimize
    calc,_=get_calculator("S","cpu")
    matcher=StructureMatcher(ltol=.2,stol=.3,angle_tol=5)
    rng=np.random.default_rng(481072)
    rows=[]
    for group in sorted(a.starts.glob("pool_*")):
        paths=sorted(group.glob("draw-*/before_relax.json"))
        if not paths:
            continue
        source,_=preoptimize(Structure.from_dict(json.loads(paths[0].read_bytes())))
        dt=rng.normal(size=(len(source),3))
        dt-=dt.mean(axis=0)
        dt*=.01/max(np.linalg.norm(dt,axis=1).max(),1e-30)
        arms=("fixed70","secant") if len(rows)%4==0 else ("secant","fixed70")
        final={}
        group_rows=[]
        for label in arms:
            atom=AseAtomsAdaptor.get_atoms(source)
            atom.calc=calc
            count=0
            actual=calc.calculate
            def tracked(*args,**kwargs):
                nonlocal count
                count+=1
                return actual(*args,**kwargs)
            calc.calculate=tracked
            t=perf_counter()
            err=None
            conv=False
            fmax=e0=None
            alpha=70.
            try:
                with _collapse_guard(calc,atom):
                    if label=="secant":
                        coords=atom.positions.copy()
                        base=atom.get_forces()
                        atom.positions=coords+dt
                        adjusted=atom.get_forces()
                        atom.positions=coords
                        estimate=np.linalg.norm(adjusted-base)/max(np.linalg.norm(dt),1e-30)
                        alpha=float(np.clip(estimate,10.,280.))
                    opt=BFGS(ExpCellFilter(atom),logfile=None,alpha=alpha)
                    conv=opt.run(fmax=.10,steps=60)
                    fmax=float(np.linalg.norm(atom.get_forces(),axis=1).max())
                    e0=float(atom.get_potential_energy())/len(atom)
                    final[label]=AseAtomsAdaptor.get_structure(atom)
            except (ValueError,RuntimeError,np.linalg.LinAlgError) as ex:
                err=repr(ex)
            finally:
                calc.calculate=actual
            group_rows.append(dict(pool=group.name,arm=label,alpha=alpha,force_calls=count,converged=bool(conv),
                                   endpoint_force=fmax,mlip_energy_per_atom=e0,s=perf_counter()-t,error=err))
        parity=len(final)==2 and matcher.fit(final["fixed70"],final["secant"]) and matcher.fit(final["secant"],final["fixed70"])
        rows.extend(dict(exact_matcher_endpoint=bool(parity),**r) for r in group_rows)
    with (a.out/"072_secant_geometry.csv").open("w") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");writer.writeheader();writer.writerows(rows)
    (a.out/"scope.json").write_text(json.dumps(dict(arm_count=len(rows),model_sha256=sha256(a.weight.read_bytes()).hexdigest(),
       scope="real P96 pre-relax source structures; frozen local NequIP potential, Stage 3 only. No convex-hull or D4 claim.",
       cap=60,force_tolerance=.10),indent=2)+"\n")


if __name__=="__main__":
    main()
