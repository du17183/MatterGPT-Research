"""Independent CPU relaxation with fixed geometry and numerical checks."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from importlib.metadata import version
from multiprocessing import get_context
import math
import os
from pathlib import Path
import signal
import sys
import time

from ase.filters import ExpCellFilter
from ase.geometry import find_mic
from ase.optimize import FIRE
from pymatgen.analysis.structure_matcher import ElementComparator,StructureMatcher
from pymatgen.core import Structure
from pymatgen.io.ase import AseAtomsAdaptor
from pymatgen.symmetry.analyzer import SpacegroupAnalyzer
import numpy as np

from io111 import emit,read,save,sha
from mattersim_evaluator import make_calculator
from structure_metrics import short_distances

H=Path(__file__).resolve().parents[1]
P13=Path("@EARLY_EXPERIMENTS_ROOT@/20261121_compute-1_mattersim_p13")
WEIGHT=P13/"models/mattersim_5m/mattersim-v1.0.0-5M.pth"
WEIGHT_SHA="e3df9fa708725e3d453140646c7d1838324b347a3d1214cf1440522146f872b5"
matcher=StructureMatcher(ltol=.2,stol=.3,angle_tol=5,primitive_cell=True,scale=True,comparator=ElementComparator())
calc=None

def init():
    import torch
    assert os.environ["CUDA_VISIBLE_DEVICES"]=="" and not torch.cuda.is_initialized()
    assert version("mattersim")=="1.2.3"
    torch.set_num_threads(1)
    global calc
    calc, identity=make_calculator(WEIGHT,WEIGHT_SHA,"cpu")
    assert not torch.cuda.is_initialized()
    save(H/"logs"/f"loader_{os.getpid()}.json",identity|{"package":version("mattersim")})

def geo(s):
    a=AseAtomsAdaptor.get_atoms(s)
    vol=float(a.get_volume())
    assert a.pbc.all() and vol>0 and np.isfinite(a.positions).all() and np.isfinite(a.cell.array).all()
    assert np.isfinite(s.frac_coords).all() and s.is_ordered
    dims=[float(x) for x in a.cell.lengths()]
    minimum=short_distances(a)["min_periodic_distance_A"]
    try:
        symmetry=int(SpacegroupAnalyzer(s,symprec=.01).get_space_group_number())
        symmetry_error=""
    except Exception as exc:
        symmetry=None
        symmetry_error=repr(exc)
    return dict(af=vol,volume_per_atom=vol/len(s),min_A=minimum,cell_lengths=dims,spacegroup=symmetry,
                symmetry_error=symmetry_error,formula=s.composition.reduced_formula,sites=len(s),
                elements=sorted(x.symbol for x in s.composition.elements))

def fits(a,b):
    return matcher.fit(a,b) and matcher.fit(b,a)

def finite(x):
    a=float(x)
    if not math.isfinite(a):
        raise ValueError("non-finite numerical output")
    return a

def deadline(*_):
    raise TimeoutError("180-second fixed per-structure deadline")

def relax(row):
    start=time.monotonic()
    out=row|dict(status="ERROR",error="",converged=False,hard_anomaly=False)
    s=None
    history=[]
    signal.signal(signal.SIGALRM,deadline)
    signal.alarm(180)
    try:
        assert sha(H/row["cif"])==row["cif_sha256"]
        s=Structure.from_file(H/row["cif"],primitive=False)
        out.update({"before_"+k:v for k,v in geo(s).items()})
        if out["before_min_A"]<.65:
            out["hard_anomaly"]=True
            raise ValueError("input minimum periodic distance below 0.65 angstrom")
        if any(z.specie.Z>94 for z in s):
            out["status"]="UNSUPPORTED"
            raise ValueError("element outside the audited model index range")
        a=AseAtomsAdaptor.get_atoms(s)
        a.calc=calc
        n=len(a)
        out["before_E_total_eV"]=finite(a.get_potential_energy())
        out["before_E_eV_atom"]=out["before_E_total_eV"]/n
        out["before_Fmax_eV_A"]=finite(np.linalg.norm(a.get_forces(),axis=1).max())
        filt=ExpCellFilter(a)
        log=H/"logs"/(row["id"]+".fire.log")
        opt=FIRE(filt,logfile=str(log))
        def checked():
            volume_ratio=a.get_volume()/out["before_af"]
            minimum=short_distances(a)["min_periodic_distance_A"]
            v={"step":opt.nsteps,"volume_ratio":volume_ratio,"minimum_A":minimum,
               "energy_per_atom":finite(a.get_potential_energy()/n),
               "fmax_atomic":finite(np.linalg.norm(a.get_forces(),axis=1).max())}
            assert all(math.isfinite(x) for x in v.values())
            history.append(v)
            if minimum<.65 or volume_ratio<=.5:
                out["hard_anomaly"]=True
                raise ValueError("periodic near-collision or cell-volume collapse")
        opt.attach(checked)
        try:
            out["converged"]=bool(opt.run(fmax=.05,steps=90))
        finally:
            out["steps"]=opt.nsteps
            end=AseAtomsAdaptor.get_structure(a)
            dest=H/"data/relaxed"/(row["id"]+".cif")
            end.to(filename=dest)
            out["relaxed_cif"]=str(dest.relative_to(H))
            out["relaxed_sha256"]=sha(dest)
        out.update({"after_"+k:v for k,v in geo(end).items()})
        out["after_E_total_eV"]=finite(a.get_potential_energy())
        out["after_E_eV_atom"]=out["after_E_total_eV"]/n
        out["after_Fmax_eV_A"]=finite(np.linalg.norm(a.get_forces(),axis=1).max())
        out["fmax_including_cell"]=finite(np.linalg.norm(filt.get_forces(),axis=1).max())
        out["E_change_eV_atom"]=out["after_E_eV_atom"]-out["before_E_eV_atom"]
        out["volume_ratio"]=out["after_af"]/out["before_af"]
        out["strain_frobenius"]=float(np.linalg.norm(np.linalg.solve(s.lattice.matrix,end.lattice.matrix)-np.eye(3)))
        delta=(end.frac_coords-s.frac_coords)@end.lattice.matrix
        d=find_mic(delta,end.lattice.matrix,True)[1]
        out["nonaffine_rms_displacement_A"]=float(np.sqrt(np.mean(d*d)))
        out["nonaffine_max_displacement_A"]=float(d.max())
        out["matched_input_output"]=bool(fits(s,end))
        out["status"]="CONVERGED" if out["converged"] else "NONCONVERGED"
    except Exception as exc:
        out["error"]=repr(exc)
        out["converged"]=False
        if isinstance(exc,TimeoutError):
            out["status"]="TIMEOUT"
    finally:
        signal.alarm(0)
        out["seconds"]=time.monotonic()-start
    save(H/"data/rows"/(row["id"]+".json"),out|{"observed_steps":history})
    return out

def check_inputs(rows):
    entries=[]
    structures={}
    for r in rows:
        x=r.copy()
        try:
            assert sha(H/r["cif"])==r["cif_sha256"]
            s=Structure.from_file(H/r["cif"],primitive=False)
            x.update(geo(s),parse=True)
            structures[r["id"]]=s
        except Exception as exc:
            x.update(parse=False,error=repr(exc))
        entries.append(x)
    clusters=defaultdict(list)
    for r in entries:
        if not r["parse"]:
            r["structure_group"]=None
            continue
        identity=r["id"]
        s=structures[identity]
        group=clusters[r["formula"]]
        for id_ in group:
            if fits(s,structures[id_]):
                r["structure_group"]=id_
                break
        else:
            group.append(identity)
            r["structure_group"]=identity
    emit(H/"data/structure_checks.csv",entries)
    return entries

def main():
    rows=read(H/"manifests/panel.json")
    assert sha(H/"P117_Sampling_Manifest.csv")==rows["manifest_sha"]
    for name in ("rows","relaxed"):
        (H/"data"/name).mkdir()
    x=rows["rows"]
    for tag in ("cif_sha256","geometry_sha256","id"):
        assert len({r[tag] for r in x})==len(x)
    check_inputs(x)
    started=time.monotonic()
    init()
    s=Structure.from_file(H/x[0]["cif"],primitive=False)
    a=AseAtomsAdaptor.get_atoms(s)
    a.calc=calc
    one=time.monotonic()
    a.get_potential_energy()
    force=a.get_forces()
    stress=a.get_stress()
    assert np.isfinite(force).all() and np.isfinite(stress).all()
    timing=time.monotonic()-one
    save(H/"manifests/cpu_gate.json",dict(status="PASS",seconds=time.monotonic()-started,first_force_stress_s=timing,
         measured_id=x[0]["id"],workers=4,force_finite=True,stress_finite=True))
    with ProcessPoolExecutor(max_workers=4,initializer=init,mp_context=get_context("spawn")) as workers:
        result=list(workers.map(relax,x,chunksize=1))
    fields=list(dict.fromkeys(k for r in result for k in r))
    emit(H/"P117_Relaxation_Results.csv",[{k:r.get(k) for k in fields} for r in result])
    save(H/"data/result.json",result)
    save(H/"manifests/timing.json",dict(wall_s=time.monotonic()-started,workers=4,
        structure_worker_seconds=sum(r["seconds"] for r in result),gpu_h=0))

if __name__=="__main__":
    main()
