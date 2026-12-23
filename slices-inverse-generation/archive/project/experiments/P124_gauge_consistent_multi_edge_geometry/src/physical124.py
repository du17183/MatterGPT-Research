"""Common frozen OAM-L CPU single-point energy and force; no relaxation."""
import importlib.metadata as metadata
import os
import warnings
from collections import Counter

from ase import Atoms
import torch
from nequip.integrations.ase import NequIPCalculator
from pymatgen.core import Lattice

from common124 import *

MODEL=ROOT.parent.parent/"runtime/cache/slices_nequip/NequIP-OAM-L-0.1__torchscript__cpu__torch2.9.0__nequip0.17.1.nequip.pth"
PANEL={"B0_stage1","B1_native_replay","B2_P6_analytic_replay","B3_full_wrong_chart","B4_full_correct_chart"}

def assess(calc,rec):
    t=time.perf_counter()
    ident=dict(id=rec["id"],arm=rec["arm"],fold=rec["fold"])
    try:
        h=np.array(rec["returned_H"]);f=np.array(rec["returned_F"])
        if not np.isfinite(h).all() or not np.isfinite(f).all():
            raise ValueError("nonfinite geometry")
        # Before allocating a periodic neighbor list, retain the finite-cell budget.
        if np.linalg.svd(h,compute_uv=False).min()<.35 or abs(np.linalg.det(h))<.3:
            return ident|dict(status="UNSAFE_CELL_NEIGHBOR_BUDGET",wall_s=time.perf_counter()-t)
        a=Atoms(rec["z"],scaled_positions=f%1,cell=h,pbc=True)
        a.calc=calc
        E=float(a.get_potential_energy())
        F=np.asarray(a.get_forces())
        if not np.isfinite(E) or not np.isfinite(F).all():
            raise ArithmeticError("nonfinite NequIP output")
        return ident|dict(status="OK",energy_eV=E,energy_eV_atom=E/len(a),
             max_force_eV_A=float(np.max(np.linalg.norm(F,axis=1))),wall_s=time.perf_counter()-t)
    except (ValueError,RuntimeError,KeyError,TypeError,ArithmeticError) as error:
        return ident|dict(status="ERROR",error=repr(error),wall_s=time.perf_counter()-t)

def main():
    assert os.environ.get("CUDA_VISIBLE_DEVICES")==""
    assert MODEL.is_file() and MODEL.stat().st_size>1000
    start=time.perf_counter()
    torch.set_num_threads(1)
    modelsha=sha_file(MODEL)
    calc=NequIPCalculator.from_compiled_model(str(MODEL),device="cpu",chemical_species_to_atom_type_map=True)
    initialization=time.perf_counter()-start
    rows=[]
    with (ROOT/"data/model_singlepoints.jsonl").open("x") as fo:
        for case in journal(ROOT/"data/48_mechanism_records.jsonl.gz"):
            if case["arm"] not in PANEL:continue
            item=assess(calc,case)
            rows.append(item);fo.write(json.dumps(item,allow_nan=False)+"\n");fo.flush()
    assert sha_file(MODEL)==modelsha
    save(ROOT/"data/physical_receipt.json",dict(n=len(rows),statuses=dict(Counter(x["status"] for x in rows)),
           device="cpu",model=str(MODEL),weight_sha256=modelsha,torch=torch.__version__,
           ase=metadata.version("ase"),nequip=metadata.version("nequip"),initialization_s=initialization,
           wall_s=time.perf_counter()-start,gpu_h=0,kind="single-point without relaxation"))
if __name__=="__main__":main()
