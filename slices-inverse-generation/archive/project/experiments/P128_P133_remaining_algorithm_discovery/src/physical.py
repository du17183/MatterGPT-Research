"""Frozen OAM-L CPU evaluation at the matched native Stage 1 geometry."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
from time import perf_counter
import signal

import numpy as np

from common import HOME, dump, append, journal, receipt, rng_key, write_csv

MODEL=HOME.parents[1]/"runtime/cache/slices_nequip/NequIP-OAM-L-0.1__torchscript__cpu__torch2.9.0__nequip0.17.1.nequip.pth"
SHA="d5471e528161b67b74391917e190aefcac87b4dc8650eb7b2af4ec56aa6bd04e"

class Deadline(BaseException):
    pass


def deadline(signal_,frame):
    raise Deadline("single-point deadline")


def init():
    import torch
    from nequip.integrations.ase import NequIPCalculator
    global calculator
    torch.set_num_threads(1)
    calculator=NequIPCalculator.from_compiled_model(str(MODEL),device="cpu",chemical_species_to_atom_type_map=True)
    signal.signal(signal.SIGALRM,deadline)


def compute(r):
    from ase import Atoms
    from ase.calculators.calculator import PropertyNotImplementedError
    start=perf_counter()
    row=dict(id=r["id"],fold=r["fold"],raw_sha=r["raw_sha"],status="FAILED")
    signal.alarm(8)
    try:
        h=np.asarray(r["H0"])
        if np.linalg.svd(h,compute_uv=False).min()<.60 or np.linalg.cond(h)>30 or abs(np.linalg.det(h))<.3:
            raise ValueError("unsafe native cell for periodic neighbour allocation")
        a=Atoms(r["symbols"],scaled_positions=np.asarray(r["F0"])%1,cell=h,pbc=True)
        a.calc=calculator
        energy=float(a.get_potential_energy())
        f=np.asarray(a.get_forces())
        stress=None
        try:
            s=np.asarray(a.get_stress())
            if np.isfinite(s).all() and s.shape==(6,):
                stress=s.tolist()
        except PropertyNotImplementedError:
            pass
        if not np.isfinite(f).all() or not np.isfinite(energy) or f.shape!=(len(a),3):
            raise ValueError("invalid potential output")
        row |= dict(status="OK",energy_atom=energy/len(a),force=f.tolist(),stress=stress,evaluated_inputs=1)
    except (Exception,Deadline) as error:
        row["error"]=repr(error)
    finally:
        signal.alarm(0)
        row["wall_s"]=perf_counter()-start
    return row


def main():
    start=perf_counter()
    p=HOME/"I15"
    p.mkdir(exist_ok=True)
    assert receipt(MODEL)==SHA
    us=HOME.parent/"P124_gauge_consistent_multi_edge_geometry/data/model_singlepoints.jsonl"
    old=journal(us)
    rows=defaultdict(list)
    for r in journal(HOME/"data/B_pairs.jsonl"):rows[r["fold"]].append(r)
    cap={"train":160,"validation":64,"discovery":96}
    intent=[r for k,v in sorted(rows.items()) for r in sorted(v,key=lambda r:rng_key("P128.force/v1/"+r["e2"]))[:cap[k]]]
    write_csv(p/"panel.csv",[{k:r[k] for k in ("id","e2","fold","raw_sha","cif_sha")} for r in intent])
    with (p/"panel.sha256").open("x") as f:
        f.write(receipt(p/"panel.csv")+"  panel.csv\n")
    outcomes=[]
    # Spawn avoids sharing a live TorchScript calculator between processes.
    with ProcessPoolExecutor(max_workers=4,initializer=init,mp_context=mp.get_context("spawn")) as pool, \
         (p/"singlepoints.jsonl").open("x",buffering=1) as f:
        for r in pool.map(compute,intent,chunksize=2):
            append(f,r)
            outcomes.append(r)
    dump(p/"point_receipt.json",dict(checkpoint=str(MODEL),checkpoint_sha256=SHA,
             older_rows=len(old),older_rows_with_full_force=sum("force" in r for r in old),force_control_same_calls=1,
             stats=Counter(r["fold"]+"_"+r["status"] for r in outcomes),
             stress_present=sum(r.get("stress") is not None for r in outcomes),
             wall_s=perf_counter()-start,gpu_h=0))
    assert receipt(MODEL)==SHA


if __name__=="__main__":
    main()
