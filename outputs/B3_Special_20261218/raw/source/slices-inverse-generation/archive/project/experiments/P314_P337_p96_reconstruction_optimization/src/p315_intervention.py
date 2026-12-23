"""Value-preserving hotspot bypasses for ceiling estimation only."""
from contextlib import contextmanager
from copy import deepcopy
from time import perf_counter_ns,process_time_ns
from pathlib import Path
from random import Random
import gzip,json,math
import numpy as np
from audit_stage import R,A,B,read,profiled,csv_write,comb
from slices.core import SLICES
import slices.core as core

def frozen_args(tape):
    args=list(tape["objective_args"])
    for j in (2,5,6,15,20):
        args[j]=np.asarray(args[j],dtype=float)
    return args

def tape_for(d):
    f=d/"inputs.json.gz"
    try:
        with gzip.open(f,"rt") as h:return json.load(h)
    except (FileNotFoundError,ValueError,EOFError):
        return {}

def compare(run_id,stage,methods,check,repeat=7):
    reference=next(iter(methods.values()))()
    for fn in methods.values():check(reference,fn())
    rows=[]
    rng=Random(314337)
    for rep in range(repeat):
        order=list(methods)
        rng.shuffle(order)
        for tag in order:
            c0=process_time_ns(); t=perf_counter_ns()
            got=methods[tag]()
            rows.append(dict(case_id=run_id,stage=stage,arm=tag,repeat=rep,wall_s=(perf_counter_ns()-t)/1e9,
                             cpu_s=(process_time_ns()-c0)/1e9,equal=True,reconstruction_not_repeated=True))
            check(reference,got)
    return rows

def eq(ref,new):
    if isinstance(ref,tuple):
        for a,b in zip(ref,new,strict=True):eq(a,b)
    elif isinstance(ref,np.ndarray):
        assert np.array_equal(ref,new,equal_nan=True)
    else:assert ref==new,(ref,new)

def targets(r,tape):
    dec=SLICES(relax_model="none")
    dec.from_SLICES(r["raw"],strategy=4,fix_duplicate_edge=True)
    def bypass():
        older=core.run_gfnff_helper
        def cached(nbf):
            assert nbf==tape["nbf"]
            return deepcopy(tape["gfnff"])
        core.run_gfnff_helper=cached
        try:return dec.get_inner_p_target()
        finally:core.run_gfnff_helper=older
    return compare(r["case_id"],"gfnff_target",{"native":dec.get_inner_p_target,"frozen_topology_bypass_ceiling":bypass},eq,3)

def objective(r,tape):
    dec=SLICES(relax_model="none")
    g=frozen_args(tape)
    probe=tape["obj_probes"][0]
    x=np.asarray(probe["x"])
    orig=dec.get_coordinates
    uv=[]
    def capture(*a):
        v=orig(*a)
        uv.append(v.copy());return v
    dec.get_coordinates=capture
    native=dec.func(x,*g)
    dec.get_coordinates=orig
    def bypass():
        dec.get_coordinates=lambda *a:uv[0]
        try:return dec.func(x,*g)
        finally:dec.get_coordinates=orig
    def same(a,b):assert math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-10)
    return compare(r["case_id"],"lbfgsb_objective",{"native_f":lambda:dec.func(x,*g),
        "same_probe_coordinate_snapshot":bypass,
        "same_probe_objective_snapshot_ceiling":lambda:native},same)

def nequip(items):
    import slices.relax_backends as rb
    from ase.calculators.calculator import all_changes
    from pymatgen.core import Structure
    from pymatgen.io.ase import AseAtomsAdaptor
    calc,_=rb.get_calculator("S","cpu")
    output=[]
    for r,v,_ in items:
        atom=AseAtomsAdaptor.get_atoms(Structure.from_file(v["result"]["cif"],primitive=False))
        atom.calc=calc
        calc.calculate(atom,("forces","stress"),all_changes)
        def forced():
            calc.calculate(atom,("forces","stress"),all_changes)
            return calc.results["forces"].copy(),calc.results["stress"].copy()
        def memory():
            return atom.get_forces(),atom.get_stress(voigt=True)
        def same(a,b):
            assert np.allclose(a[0],b[0],rtol=0,atol=1e-12)
            aa=a[1]
            if aa.shape==(3,3):aa=aa.reshape(-1)[[0,4,8,5,2,1]]
            bb=b[1]
            if bb.shape==(3,3):bb=bb.reshape(-1)[[0,4,8,5,2,1]]
            assert np.allclose(aa,bb,rtol=0,atol=1e-12)
        output+=compare(r["case_id"],"nequip_relax_force_substage",{"native_forward":forced,"same_configuration_ASE_cache":memory},same,3)
    return output

def main():
    top={x["stage"] for x in read(A/"profile_receipt.json")["top3"]}
    records=[];errors=[]
    ss={}
    for r,v,d in profiled():
        if v["result"]["status"]=="UNIQUE_CIF":
            ss.setdefault(r["stratum"],[]).append((r,v,d))
    success=[item for s in ("fast","slow") for item in ss[s][::max(1,len(ss[s])//3)][:3]]
    for r,v,d in success:
        tape=tape_for(d)
        for stage,method,key in [("gfnff_target",targets,"gfnff"),("lbfgsb",objective,"objective_args")]:
            if stage not in top:continue
            if key not in tape:
                errors.append(dict(case_id=r["case_id"],stage=stage,details="missing observed tape"))
                continue
            try:records.extend(method(r,tape))
            except Exception as exc:errors.append(dict(case_id=r["case_id"],stage=stage,details=repr(exc)))
    if any("nequip_relax" in q for q in top):
        try:records.extend(nequip(success[:2]+success[-2:]))
        except Exception as exc:errors.append(dict(case_id="stage_batch",stage="nequip_relax_force_substage",details=repr(exc)))
    assert records
    csv_write(B/"P315_Bottleneck_Intervention.csv",records)
    if errors:csv_write(B/"P315_Intervention_Failures.csv",errors)
    summary=[]
    for s in sorted(set((r["stage"],r["arm"]) for r in records)):
        summary.append(dict(stage=s[0],arm=s[1],**comb([r["wall_s"] for r in records if (r["stage"],r["arm"])==s])))
    (B/"intervention_receipt.json").write_text(json.dumps(dict(summary=summary,failures=errors),indent=2)+"\n")
    print(summary,flush=True)
if __name__=="__main__":main()
