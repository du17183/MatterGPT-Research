"""Measured CPU relaxer mechanisms on fixed Stage2 geometry, never an L/DFT evaluation."""
from collections import defaultdict
from time import perf_counter_ns
import traceback
import numpy as np
from scipy.linalg import cho_factor,cho_solve,null_space
from ase.calculators.calculator import all_changes
from ase.neighborlist import neighbor_list, primitive_neighbor_list
from ase.optimize import BFGS
from pymatgen.core import Structure
from pymatgen.io.ase import AseAtomsAdaptor
from slices.core import SLICES
from slices.relax_backends import _cell_filter,get_calculator
from nequip.data import AtomicDataDict as AD
from audit_stage import R,profiled,csv_write
from p315_intervention import tape_for
from algebra import point_args
from experiment_utils import run,compare_values

def geometry(t):
    a=point_args(t)
    g,z=SLICES.convert_params(np.array(t["optimizer_result"]["x"]),a[0],a[7]-1,a[19],a[20])
    arc=a[6]@np.vstack((a[5],z)) if z is not None else a[6]@a[5]
    pos=SLICES.get_coordinates(arc,a[7],a[8],a[9])
    return AseAtomsAdaptor.get_atoms(Structure(np.linalg.cholesky(g),a[16],pos))

def forces_stress(calc,a):
    a.calc=calc
    return np.r_[a.get_forces().ravel(),a.get_stress().ravel()]

def fresh(calc,a):
    calc.calculate(a,["forces","stress"],all_changes)
    return np.r_[calc.results["forces"].ravel(),calc.results["stress"].ravel()]

def repeat_forced(calc,a):
    calc.calculate(a,["forces"],all_changes)
    f=calc.results["forces"].copy()
    calc.calculate(a,["stress"],all_changes)
    return np.r_[f.ravel(),calc.results["stress"].ravel()]

def with_native_cache(calc,a):
    calc.reset()
    return forces_stress(calc,a)

def keys(i,j,s):
    a=np.c_[i,j,s]
    return np.array(sorted(tuple(line) for line in a),dtype=int).reshape(-1,5)

def pairs(a,cut):
    return keys(*neighbor_list("ijS",a,cut))

def neighbor_check(rows,extras,r,a,cut):
    skin=.40
    pairs0=pairs(a,cut+skin)
    b=a.copy()
    random=np.random.default_rng(17509)
    b.positions+=random.uniform(-.02,.02,size=b.positions.shape)
    b.set_cell(np.asarray(a.cell)@np.diag([1.002,.998,1.001]),scale_atoms=True)
    affine=np.linalg.solve(a.cell,b.cell)
    residual=b.positions-a.positions@affine
    safe=(cut+skin)*np.linalg.svd(affine,compute_uv=False)[-1]-2*np.max(np.linalg.norm(residual,axis=1))>cut
    def guarded():
        if not safe:return pairs(b,cut)
        delta=b.positions[pairs0[:,1]]-b.positions[pairs0[:,0]]+pairs0[:,2:]@b.cell
        filt=np.linalg.norm(delta,axis=1)<cut
        return pairs0[filt]
    # Raw ordering is intentionally retained as an independent check in the evidence.
    def primitive():
        return keys(*primitive_neighbor_list("ijS",b.pbc,b.cell.array,b.positions,cut))
    run(rows,"D17",r,{"ase_rebuild":lambda:pairs(b,cut),"ase_primitive":primitive,"guarded_skin":guarded},
        lambda x,y:(np.array_equal(x,y),float(len(set(map(tuple,x))^set(map(tuple,y))))),loops=3,repeats=4)
    c=b.copy()
    c.positions[0]+=b.cell.array[0]
    displacement=np.max(np.linalg.norm(c.positions-a.positions@affine,axis=1))
    mirrored_fallback=(cut+skin)*np.linalg.svd(affine,compute_uv=False)[-1]-2*displacement<=cut
    extras.append(dict(case_id=r["case_id"],rcut=cut,skin=skin,certified=bool(safe),image_gauge_fallback=bool(mirrored_fallback),
        candidate_pairs=len(pairs0),true_pairs=len(pairs(b,cut))))

class BfgsTrace(BFGS):
    def __init__(self,*a,**k):
        self.hessians=[]
        super().__init__(*a,**k)
    def prepare_step(self,pos,gradient):
        direction,length=super().prepare_step(pos,gradient)
        self.hessians.append((self.H.copy(),np.asarray(gradient).ravel().copy()))
        return direction,length

def eig(H,f):
    d,V=np.linalg.eigh(H)
    return V@((V.T@f)/abs(d))

def hessian_check(rows,extras,r,a,calc):
    a=a.copy()
    a.calc=calc
    opt=BfgsTrace(_cell_filter(a),logfile=None)
    opt.run(fmax=.05,steps=4)
    n=len(a)
    t=np.zeros((3*(n+3),3))
    t[:n*3]=np.tile(np.eye(3),(n,1))/np.sqrt(n)
    q=null_space(t.T)
    for idx,(H,f) in enumerate(opt.hessians):
        snap=dict(r,case_id=r["case_id"]+f"/step{idx}")
        if len(f)!=len(t):raise ValueError("Cell filter degrees of freedom changed")
        def guarded():
            try:return cho_solve(cho_factor(H),f)
            except np.linalg.LinAlgError:return eig(H,f)
        def solve():
            return np.linalg.solve(H,f) if np.linalg.eigvalsh(H)[0]>0 else eig(H,f)
        def ldl_solve():
            from scipy.linalg import solve as solve_sym
            return solve_sym(H,f,assume_a="sym") if np.linalg.eigvalsh(H)[0]>0 else eig(H,f)
        run(rows,"D18",snap,{"ase_eigh":lambda:eig(H,f),"dense_solve":solve,
             "lapack_symmetric":ldl_solve,"cholesky_guard":guarded},lambda a,b:compare_values(a,b,1e-10),loops=6,repeats=4)
        def projection(x):return x-t@(t.T@x)
        def red():return q@eig(q.T@H@q,q.T@f)
        run(rows,"D20",snap,{"projected_full_eigh":lambda:projection(eig(H,f)),
            "explicit_full_projector":lambda:(np.eye(len(f))-t@t.T)@eig(H,f),
            "refit_reduced_eigh":red,
            "refit_reduced_cholesky":lambda:q@cho_solve(cho_factor(q.T@H@q),q.T@f) if np.linalg.eigvalsh(q.T@H@q)[0]>0 else red()},
            lambda a,b:compare_values(a,b,1e-8),loops=6,repeats=4)
        extras.append(dict(case_id=snap["case_id"],D18_positive=bool(np.linalg.eigvalsh(H)[0]>0),
            D20_off_block=float(np.linalg.norm(t.T@H@q)),D20_net_force=float(np.linalg.norm(t.T@f)),
            D20_max_displacement_difference=float(np.max(abs(red()-projection(eig(H,f)))))))

def batch_check(rows,extra,cases,calc):
    from ase import Atoms
    # Compare per-model evaluation vs arranged disjoint graph with identical source fields.
    def values(a):
        return np.concatenate([a[AD.TOTAL_ENERGY_KEY].detach().numpy().ravel(),a[AD.FORCE_KEY].detach().numpy().ravel(),
            a[AD.STRESS_KEY].detach().numpy().ravel()])
    for k in range(0,len(cases)-1,2):
        (x,a),(y,b)=cases[k:k+2]
        row=dict(x,case_id=x["case_id"]+"+"+y["case_id"])
        def data():return [calc.atoms_to_data(z) for z in [a,b]]
        d=data()
        def scalar_call():return np.concatenate([values(calc.call_model(g.copy())) for g in d])
        def batch(cached):
            bundle=AD.batched_from_list(d if cached else data())
            ans=calc.call_model(bundle)
            return np.concatenate([values(AD.frame_from_batched(ans,i)) for i in range(2)])
        try:
            run(rows,"D19",row,{"scalar_model_calls":scalar_call,"scalar_rebuild":lambda:np.concatenate([values(calc.call_model(g)) for g in data()]),
               "pyg_style_batch":lambda:batch(False),"cached_graph_batch":lambda:batch(True)},
                lambda a,b:compare_values(a,b,1e-5),loops=2,repeats=4)
            extra.append(dict(case_id=row["case_id"],status="MEASURED",error=""))
        except Exception as e:
            extra.append(dict(case_id=row["case_id"],status="BATCH_ERROR",error=repr(e),traceback=traceback.format_exc()))

def main():
    calc,_=get_calculator("S","cpu")
    neigh=next((x for x in calc.transforms if "NeighborList" in type(x).__name__),None)
    cut=getattr(neigh,"r_max",None)
    if cut is None:cut=getattr(neigh,"cutoff",4.0)
    (R/"manifests/relax_cutoff.txt").write_text(str(type(neigh))+" "+str(neigh)+" cutoff "+str(cut)+"\n")
    cut=float(cut)
    selected=defaultdict(list)
    for r,result,d in profiled():
        if len(selected[r["stratum"]])>=4:continue
        t=tape_for(d)
        if "optimizer_result" in t and "objective_args" in t:
            try:selected[r["stratum"]].append((r,geometry(t)))
            except (ValueError,np.linalg.LinAlgError):continue
    rows=[];nn=[];hh=[];bb=[];fail=[]
    cases=[x for group in selected.values() for x in group]
    for r,a in cases:
        for label,fn in [
            ("D16",lambda:run(rows,"D16",r,{"ase_native_cache":lambda:with_native_cache(calc,a),
                "forced_two_calls":lambda:repeat_forced(calc,a),"explicit_one_call":lambda:fresh(calc,a)},
                lambda a,b:compare_values(a,b,1e-10),loops=2,repeats=4)),
            ("D17",lambda:neighbor_check(rows,nn,r,a,cut)),
            ("D18/D20",lambda:hessian_check(rows,hh,r,a,calc))]:
            try:fn()
            except Exception as err:fail.append(dict(case_id=r["case_id"],direction=label,error=repr(err),traceback=traceback.format_exc()))
    batch_check(rows,bb,cases,calc)
    for name,data in [("relax_pilots",rows),("relax_neighbors",nn),("relax_hessian",hh),("relax_batch",bb),("relax_failures",fail)]:
        csv_write(R/"manifests"/(name+".csv"),data)
    print("relax pilots",len(cases),len(rows),len(nn),len(hh),len(bb),len(fail),flush=True)
if __name__=="__main__":main()
