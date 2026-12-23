"""Paired same-potential geometry trials on real P96 starts."""
from argparse import ArgumentParser
from collections import Counter
from decimal import Decimal, localcontext
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
from ase.constraints import FixSymmetry
from ase.filters import ExpCellFilter, UnitCellFilter
from ase.optimize import BFGS, BFGSLineSearch, FIRE, GPMin, LBFGS
from pymatgen.analysis.structure_matcher import StructureMatcher
from pymatgen.core import Structure
from pymatgen.io.ase import AseAtomsAdaptor
from graph_and_decode_probes import write


def check_cutoff(s,case,cutoff=4.5):
    i,j,im,d=s.get_neighbor_list(cutoff+1e-4)
    r=s.frac_coords
    l=s.lattice.matrix
    rows=[]
    with localcontext() as c:
        c.prec=64
        for u,v,image,h in zip(i,j,im,d):
            if abs(h-cutoff)>1e-4:
                continue
            f=[Decimal(float(r[v,k]))-Decimal(float(r[u,k]))+Decimal(int(image[k])) for k in range(3)]
            q=[sum(f[k]*Decimal(float(l[k,b])) for k in range(3)) for b in range(3)]
            exact=sum(x*x for x in q)
            calc=float(np.linalg.norm((r[v]-r[u]+image)@l))
            rows.append(dict(case=case,i=u,j=v,distance_A=calc,float_accept=calc<cutoff,
                 high_precision_accept=exact<Decimal(cutoff)**2,float_agrees=(calc<cutoff)==(exact<Decimal(cutoff)**2)))
    return rows


def main():
    ap=ArgumentParser()
    for name in ("upstream","force_s","force_l","starts","output"):
        ap.add_argument(name,type=Path)
    a=ap.parse_args()
    a.output.mkdir(parents=True)
    os.environ.update(SLICES_DEVICE="cpu",SLICES_NEQUIP_MODEL_S=str(a.force_s),SLICES_NEQUIP_MODEL_L=str(a.force_l),
                      SLICES_MODEL_CACHE=str(a.output/'model_cache'),HF_HUB_OFFLINE='1')
    sys.path.insert(0,str(a.upstream/'src'))
    from slices.relax_backends import get_calculator, _collapse_guard, preoptimize
    calc,_=get_calculator("S","cpu")
    high,_=get_calculator("L","cpu")
    matcher=StructureMatcher(ltol=.2,stol=.3,angle_tol=5)
    chosen={}
    for path in sorted(a.starts.glob("pool*/draw*/before_relax.json")):
        chosen.setdefault(path.parents[1].name,path)
    rng=np.random.default_rng(48090013)
    receipts=[]
    cut=[]
    curves=[]
    parity=[]
    for group,path in sorted(chosen.items()):
        s=Structure.from_dict(json.loads(path.read_bytes()))
        s,_=preoptimize(s)
        cid=group+'-'+path.parent.name
        rows=[]
        cut.extend(check_cutoff(s,cid))
        direct=AseAtomsAdaptor.get_atoms(s)
        direct.calc=calc
        ix=np.arange(len(direct))[::-1]
        reverse=direct[ix]
        reverse.calc=calc
        parity.append(dict(case=cid,energy_delta_eV=float(abs(direct.get_potential_energy()-reverse.get_potential_energy())),
                           max_unpermuted_force_delta=float(abs(direct.get_forces()-reverse.get_forces()[ix]).max())))
        direction=rng.normal(size=s.cart_coords.shape)
        direction-=direction.mean(axis=0)
        direction/=np.linalg.norm(direction)
        arms=("BFGS","LBFGS","LineSearch","GPMin","unit_default","unit_2x","Niggli","perturbed","FIRE_start","sym_release","sym_full")
        for label in arms:
            start=s.get_reduced_structure() if label=="Niggli" else s
            atom=AseAtomsAdaptor.get_atoms(start)
            if label=="perturbed":
                atom.positions+=.17*direction
            atom.calc=calc
            n=0
            calls=0
            error=''
            converged=False
            e0=e1=fh=fl=stress=l0=l1=volume=None
            fexit=None
            endpoint=None
            original=calc.calculate
            def count(*args,**kw):
                nonlocal calls
                calls+=1
                return original(*args,**kw)
            calc.calculate=count
            t0=perf_counter()
            try:
                with _collapse_guard(calc,atom):
                    if label.startswith("sym_"):
                        atom.set_constraint(FixSymmetry(atom,symprec=.015))
                    e0=float(atom.get_potential_energy())
                    if label in ("sym_release","FIRE_start"):
                        trial=(FIRE if label=="FIRE_start" else BFGS)(ExpCellFilter(atom),logfile=None)
                        trial.run(fmax=.10,steps=8)
                        n=trial.nsteps
                        atom.set_constraint()
                    target=ExpCellFilter(atom)
                    if label.startswith("unit_"):
                        target=UnitCellFilter(atom,cell_factor=len(atom)*(2 if label=="unit_2x" else 1))
                    opt={"GPMin":GPMin,"LBFGS":LBFGS,"LineSearch":BFGSLineSearch}.get(label,BFGS)(target,logfile=None)
                    converged=bool(opt.run(fmax=.10,steps=50-n))
                    n+=opt.nsteps
                    e1=float(atom.get_potential_energy())
                    fl=float(np.linalg.norm(atom.get_forces(apply_constraint=False),axis=1).max())
                    stress=float(abs(atom.get_stress(apply_constraint=False)).max())
                    endpoint=AseAtomsAdaptor.get_structure(atom)
                    volume=endpoint.volume/len(endpoint)
                if label in ("BFGS","FIRE_start"):
                    atom.calc=high
                    l1=float(atom.get_potential_energy())/len(atom)
                    fh=float(np.linalg.norm(atom.get_forces(apply_constraint=False),axis=1).max())
            except (RuntimeError,ValueError,NotImplementedError,AssertionError,np.linalg.LinAlgError) as exc:
                error=f"{type(exc).__name__}: {exc}"
            finally:
                calc.calculate=original
            wall=perf_counter()-t0
            if endpoint is not None and not error:
                fexit=label+".json"
                enddir=a.output/cid
                enddir.mkdir(exist_ok=True)
                (enddir/fexit).write_text(json.dumps(endpoint.as_dict())+"\n")
            rows.append(dict(case=cid,atoms=len(s),arm=label,start_sha256=sha256(path.read_bytes()).hexdigest(),wall_s=wall,
                             steps=n,calls=calls,converged=converged,initial_e0_eV=e0,endpoint_e0_eV=e1,max_force_e0=fl,max_stress_e0=stress,
                             endpoint_eL_eV_atom=l1,max_force_eL=fh,volume_per_atom=volume,error=error,endpoint_json=fexit))
        base=rows[0]
        if base["endpoint_json"]:
            b=Structure.from_dict(json.loads((a.output/cid/base["endpoint_json"]).read_bytes()))
            for row in rows:
                if row['endpoint_json']:
                    c=Structure.from_dict(json.loads((a.output/cid/row["endpoint_json"]).read_bytes()))
                    row['baseline_structure_match']=matcher.fit(b,c) and matcher.fit(c,b)
            u=rng.normal(size=(5,len(b),3))
            u-=u.mean(axis=1,keepdims=True)
            u/=np.linalg.norm(u.reshape(5,-1),axis=1)[:,None,None]
            atom=AseAtomsAdaptor.get_atoms(b)
            for k,d in enumerate(u):
                vals=[]
                for eps in (.005,.01):
                    f=[]
                    for sign in (1,-1):
                        copy=atom.copy()
                        copy.positions=atom.positions+sign*eps*d
                        copy.calc=calc
                        f.append(copy.get_forces())
                    vals.append(float(-np.sum(d*(f[0]-f[1]))/(2*eps)))
                curves.append(dict(case=cid,direction=k,curvature_005=vals[0],curvature_010=vals[1],
                                   negative_both=vals[0]<0 and vals[1]<0))
        receipts.extend(rows)
        write(a.output/'041-048_geometry.csv',receipts)
        write(a.output/'028_directional_hvp.csv',curves)
        write(a.output/'045_reordered_force.csv',parity)
        write(a.output/'046_cutoff.csv',cut)
        print(cid,[(r['arm'],r['steps'],r['error'][:90]) for r in rows],flush=True)
    (a.output/'scope.json').write_text(json.dumps(dict(cases=len(chosen),arms=len(receipts),fmax=.10,max_steps=50,
        potential_SHA_S=sha256(a.force_s.read_bytes()).hexdigest(),potential_SHA_L=sha256(a.force_l.read_bytes()).hexdigest(),
        scope="Stage 3 fixed-start probes; L retesting is a force and energy surrogate, not a convex hull",
        sym="initial or persistent ASE FixSymmetry, followed by unconstrained force evaluation",
        checks=Counter(r['error']!='' for r in receipts)),indent=2)+'\n')


if __name__=="__main__":
    main()
