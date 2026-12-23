"""Actual small/large NequIP trial using a large-potential acceptance test."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
from ase.filters import ExpCellFilter
from ase.optimize import BFGS
from pymatgen.analysis.structure_matcher import StructureMatcher
from pymatgen.core import Structure
from pymatgen.io.ase import AseAtomsAdaptor

from graph_and_decode_probes import write


def run(a):
    sys.path.insert(0,str(a.upstream/'src'))
    os.environ.update(SLICES_DEVICE='cpu',SLICES_NEQUIP_MODEL_S=str(a.small),SLICES_NEQUIP_MODEL_L=str(a.large),
        SLICES_MODEL_CACHE=str(a.output/'force_cache'),HF_HUB_OFFLINE='1')
    from slices.relax_backends import _collapse_guard, get_calculator, preoptimize
    small,_=get_calculator('S','cpu')
    large,_=get_calculator('L','cpu')
    cases={}
    for path in sorted(a.starts.glob('pool*/draw*/before_relax.json')):
        cases.setdefault(path.parents[1].name,path)
    params=(('large_only',0.,0),('always_small',1.,8),('guarded_small',.25,8))
    receipts=[]
    matcher=StructureMatcher(ltol=.2,stol=.3,angle_tol=5)
    for case,path in sorted(cases.items()):
        crystal,_=preoptimize(Structure.from_dict(json.loads(path.read_bytes())))
        endpoints={}
        for label,limit,warm in params:
            start=AseAtomsAdaptor.get_atoms(crystal)
            atom=start.copy()
            counts=[0,0]
            methods=[small.calculate,large.calculate]
            def small_count(*args,**kw):
                counts[0]+=1
                return methods[0](*args,**kw)
            def large_count(*args,**kw):
                counts[1]+=1
                return methods[1](*args,**kw)
            small.calculate=small_count
            large.calculate=large_count
            base=trial=ef=fmax=None
            accepted=False
            err=''
            converged=False
            tick=perf_counter()
            try:
                start.calc=large
                base=float(start.get_potential_energy())/len(start)
                if warm:
                    atom.calc=small
                    with _collapse_guard(small,atom):
                        BFGS(ExpCellFilter(atom),logfile=None,maxstep=.05).run(fmax=.1,steps=warm)
                    atom.calc=large
                    trial=float(atom.get_potential_energy())/len(atom)
                    cell_shift=np.linalg.norm(np.linalg.solve(np.asarray(start.cell),np.asarray(atom.cell))-np.eye(3))
                    if label=="always_small" or (np.isfinite(trial) and trial<=base and cell_shift<=limit):
                        accepted=True
                    else:
                        atom=start.copy()
                atom.calc=large
                with _collapse_guard(large,atom):
                    opt=BFGS(ExpCellFilter(atom),logfile=None,maxstep=.1)
                    converged=bool(opt.run(fmax=.1,steps=40))
                    ef=float(atom.get_potential_energy())/len(atom)
                    fmax=float(np.linalg.norm(atom.get_forces(),axis=1).max())
                endpoints[label]=AseAtomsAdaptor.get_structure(atom)
            except (RuntimeError,ValueError,np.linalg.LinAlgError) as exc:
                err=f'{type(exc).__name__}: {exc}'
            finally:
                small.calculate,large.calculate=methods
            cmp=endpoints.get('large_only')
            me=endpoints.get(label)
            both=bool(cmp and me and matcher.fit(cmp,me) and matcher.fit(me,cmp))
            receipts.append(dict(case=case,method=label,converged=converged,small_evals=counts[0],large_evals=counts[1],
                                 total_s=perf_counter()-tick,accepted_small=accepted,large_initial=base,large_on_trial=trial,
                                 large_final=ef,max_force=fmax,both_match_large=both,error=err))
        write(a.output/'047_multifidelity_trust.csv',receipts)
    (a.output/'scope.json').write_text(json.dumps(dict(ncases=len(cases),proposal='ASE BFGS on small checkpoint',
        guard='non-increasing energy on frozen L and cell strain norm <=0.25',max_L_steps=40,
        convergence_fmax=.1,stability='same-proxy fixed-start test, no calibrated hull'),indent=2)+'\n')


if __name__=='__main__':
    p=ArgumentParser()
    for n in ('upstream','small','large','starts','output'):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    a.output.mkdir(parents=True)
    run(a)
