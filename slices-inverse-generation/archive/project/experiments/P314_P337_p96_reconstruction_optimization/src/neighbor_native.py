"""D17 against the actual shipped NequIP neighbor transform, sorted only for verification."""
from collections import defaultdict
import numpy as np
import torch
from ase.neighborlist import neighbor_list
from nequip.data import from_ase,AtomicDataDict as AD
from slices.relax_backends import get_calculator
from audit_stage import R,profiled,csv_write
from p315_intervention import tape_for
from relax_pilots import geometry,keys,pairs
from experiment_utils import run,compare_values

def main():
    calc,_=get_calculator("S","cpu")
    transforms=[t for t in calc.transforms if "NeighborList" in type(t).__name__]
    if len(transforms)!=1:raise ValueError("Unknown decoder neighbor transform")
    neighbor=transforms[0];cut=neighbor.r_max
    rows=[];diag=[];counts=defaultdict(int)
    for r,_,d in profiled():
        if counts[r["stratum"]]>=4:continue
        t=tape_for(d)
        if "optimizer_result" not in t:continue
        a=geometry(t);counts[r["stratum"]]+=1
        b=a.copy()
        b.positions+=np.random.default_rng(17509).uniform(-.02,.02,size=b.positions.shape)
        b.set_cell(np.asarray(a.cell)@np.diag([1.002,.998,1.001]),scale_atoms=True)
        skin=.4
        edge=pairs(a,cut+skin)
        T=np.linalg.solve(a.cell,b.cell)
        dx=b.positions-a.positions@T
        safe=(cut+skin)*np.linalg.svd(T,compute_uv=False)[-1]-2*np.linalg.norm(dx,axis=1).max()>cut
        def as_pairs(d):
            return np.c_[d[AD.EDGE_INDEX_KEY].detach().numpy().T,d[AD.EDGE_CELL_SHIFT_KEY].detach().numpy()].astype(int)
        raw=from_ase(b)
        def search():return as_pairs(neighbor(raw.copy()))
        def reuse():
            if not safe:return search()
            dx=b.positions[edge[:,1]]-b.positions[edge[:,0]]+edge[:,2:]@b.cell
            return edge[np.linalg.norm(dx,axis=1)<cut]
        def eq(a,b):return set(map(tuple,a))==set(map(tuple,b)),len(set(map(tuple,a))^set(map(tuple,b)))
        run(rows,"D17",r,{"native_nequip_transform":search,"ase_rebuild_sorted":lambda:pairs(b,cut),
            "guarded_skin_only":reuse,"guarded_skin_with_setup":lambda:(pairs(a,cut+skin),reuse())[1]},eq,loops=4,repeats=4)
        d0=calc.atoms_to_data(b)
        chosen=reuse()
        before=calc.call_model(d0.copy())
        d0[AD.EDGE_INDEX_KEY]=torch.tensor(np.ascontiguousarray(chosen[:,:2].T),dtype=torch.long)
        d0[AD.EDGE_CELL_SHIFT_KEY]=torch.tensor(np.ascontiguousarray(chosen[:,2:]),dtype=d0[AD.POSITIONS_KEY].dtype)
        after=calc.call_model(d0)
        fe=float((after[AD.FORCE_KEY]-before[AD.FORCE_KEY]).abs().max().item())
        ee=float((after[AD.TOTAL_ENERGY_KEY]-before[AD.TOTAL_ENERGY_KEY]).abs().max().item())
        se=float((after[AD.STRESS_KEY]-before[AD.STRESS_KEY]).abs().max().item())
        diag.append(dict(case_id=r["case_id"],active_backend=neighbor.backend,pruner=bool(neighbor._pruner),
            certified=bool(safe),same_order=bool(np.array_equal(search(),chosen)),same_edges=bool(eq(search(),chosen)[0]),
            force_max_abs=fe,energy_max_abs=ee,stress_max_abs=se))
    csv_write(R/"manifests/neighbor_native_pilots.csv",rows)
    csv_write(R/"manifests/neighbor_native_guard.csv",diag)
    print("native neighbor",len(diag),diag[0],flush=True)
if __name__=="__main__":main()
