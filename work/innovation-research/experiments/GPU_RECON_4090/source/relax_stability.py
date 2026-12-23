"""Repeat the frozen cell/ion optimizer with matched device and structure pairs."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
import torch

p=argparse.ArgumentParser()
for name in ("upstream","old","fresh","output","s_cpu","s_gpu","l_cpu"):
    p.add_argument(name,type=Path)
p.add_argument("--l-gpu",type=Path)
p.add_argument("--fresh-count",type=int,default=3)
a=p.parse_args()
sys.path.insert(0,str(a.upstream/"src"))
from slices import relax_backends as backend
from pymatgen.analysis.structure_matcher import StructureMatcher
from pymatgen.core import Structure
from pymatgen.io.ase import AseAtomsAdaptor
from nequip.data import AtomicDataDict as AData

torch.set_num_threads(1)
torch.set_num_interop_threads(1)
torch.backends.cuda.matmul.fp32_precision="ieee"
a.output.mkdir(parents=True,exist_ok=False)
cases=[(f"n13_{name}",a.old/f"c000-{name}/before_relax.json") for name in ("b3","trf_jac","guarded")]
paths=sorted(a.fresh.glob("pool_*/draw-*/before_relax.json"))
selected=[paths[i] for i in np.linspace(0,len(paths)-1,min(len(paths),a.fresh_count)).astype(int)]
cases.extend((f"fresh_{path.parent.parent.name}_{path.parent.name}",path) for path in selected)
structs={name:Structure.from_dict(json.loads(path.read_bytes())) for name,path in cases}
matcher=StructureMatcher(ltol=.2,stol=.3,angle_tol=5)
loose=StructureMatcher(ltol=.3,stol=.5,angle_tol=10)
models={("S","cpu"):a.s_cpu,("S","cuda"):a.s_gpu,("L","cpu"):a.l_cpu}
if a.l_gpu is not None:
    models["L","cuda"]=a.l_gpu
loaded={}
model_records=[]
for (size,device),file in models.items():
    t=perf_counter()
    try:
        calc=backend._load_calculator(str(file),device)
        backend._self_test(calc)
    except (RuntimeError, ValueError) as exc:
        if size!="L":
            raise
        model_records.append(dict(size=size,device=device,path=str(file),status="MODEL_LOAD_OR_SELFTEST_FAILURE",error=repr(exc)))
        continue
    loaded[size,device]=calc
    backend._CALCULATORS[size,device]=(calc,file.name)
    model_records.append(dict(size=size,device=device,path=str(file),load_selftest_s=perf_counter()-t,
                              sha256=hashlib.sha256(file.read_bytes()).hexdigest(),status="PASS",
                              neighbor_backends=[dict(backend=x.backend,cutoff=x.r_max) for x in calc.transforms if hasattr(x,"backend")]))
(a.output/"models.json").write_text(json.dumps(model_records,indent=2)+"\n")
initial={}
trajectories={}
raw=[]
pair=[]
records=[]

def energy_force(calc, structure):
    atoms=AseAtomsAdaptor.get_atoms(structure)
    atoms.calc=calc
    e=atoms.get_potential_energy()
    f=atoms.get_forces()
    s=atoms.get_stress(voigt=False)
    return e,f,s

def trace(case, structure, device, repeat):
    calc=loaded["S",device]
    relax=backend.NequIPRelaxer.__new__(backend.NequIPRelaxer)
    relax.name,relax.optimizer,relax.device="nequip-s","BFGS",device
    relax.relax_calc=calc
    relax.energy_calc=None
    calls=[]
    calculated=calc.calculate
    def observer(atoms=None,*args,**kwargs):
        t=perf_counter()
        output=calculated(atoms,*args,**kwargs)
        current=atoms if atoms is not None else calc.atoms
        if current is not None:
            calls.append(dict(position=current.positions.copy(),cell=current.cell.array.copy(),
                              energy=calc.results["energy"],
                              force=calc.results["forces"].copy(),stress=np.asarray(calc.results["stress"]).copy(),
                              wall_s=perf_counter()-t))
        return output
    calc.calculate=observer
    t=perf_counter()
    try:
        result=relax.relax(structure,fmax=.2,steps=100)
    except (RuntimeError,ValueError,ArithmeticError) as exc:
        return dict(case=case,device=device,run=repeat,wall_s=perf_counter()-t,error=repr(exc)), None, calls
    finally:
        calc.calculate=calculated
    final=result["final_structure"]
    atoms=AseAtomsAdaptor.get_atoms(final)
    atoms.calc=calc
    gradient=backend._cell_filter(atoms).get_forces()
    maximum=float(np.linalg.norm(gradient,axis=1).max())
    output=dict(case=case,device=device,run=repeat,wall_s=perf_counter()-t,
                energy_per_atom=result["trajectory"].energies[-1]/len(final), steps=result["steps"],
                volume=final.volume,atoms=len(final),retry=result["retry"],preoptimized=result["preoptimized"],
                combined_fmax=maximum,converged=maximum <= .2,evaluations=len(calls),
                calculator_wall_s=sum(c["wall_s"] for c in calls))
    return output, final, calls

def graph(calc, atoms):
    d=calc.atoms_to_data(atoms)
    edge=d[AData.EDGE_INDEX_KEY].mT.detach().cpu().numpy()
    shifts=d[AData.EDGE_CELL_SHIFT_KEY].detach().cpu().numpy().astype(int)
    order=np.column_stack((edge,shifts))
    sorted_order=np.asarray(sorted(map(tuple,order)))
    pos=atoms.positions
    lengths=np.linalg.norm(pos[edge[:,1]]-pos[edge[:,0]]+shifts@atoms.cell.array,axis=1)
    return order,sorted_order,lengths,d[AData.ATOM_TYPE_KEY].detach().cpu().numpy()

graph_rows=[]
for case,structure in structs.items():
    base_structure,_=backend.preoptimize(structure)
    orig=AseAtomsAdaptor.get_atoms(base_structure)
    reverse=np.arange(len(orig)-1,-1,-1)
    for size in ("S","L"):
        if (size,"cuda") not in loaded or (size,"cpu") not in loaded:
            continue
        ac,ag=loaded[size,"cpu"],loaded[size,"cuda"]
        g1,g2=graph(ac,orig),graph(ag,orig)
        orig.calc=ag
        default_e=orig.get_potential_energy()
        default_f=orig.get_forces().copy()
        alt=orig[reverse]
        alt.calc=ag
        perm_e=alt.get_potential_energy()
        perm_f=alt.get_forces()[reverse]
        tf=orig.copy()
        tf.calc=ag
        ag.reset()
        torch.backends.cuda.matmul.fp32_precision="tf32"
        tf_e=tf.get_potential_energy()
        tf_f=tf.get_forces().copy()
        torch.backends.cuda.matmul.fp32_precision="ieee"
        graph_rows.append(dict(case=case,size=size,natoms=len(orig),edges_cpu=len(g1[0]),edges_gpu=len(g2[0]),
                               identical_order=bool(np.array_equal(g1[0],g2[0])),
                               identical_edge_multiset=bool(np.array_equal(g1[1],g2[1])),
                               identical_type_indices=bool(np.array_equal(g1[3],g2[3])),
                               maximum_neighbor_distance_A=float(g1[2].max()),
                               tf32_matmul_energy_delta_eV_atom=abs(tf_e-default_e)/len(orig),
                               tf32_matmul_force_max_delta=float(abs(tf_f-default_f).max()),
                               permuted_energy_delta_eV_atom=abs(perm_e-default_e)/len(orig),
                               permuted_force_max_delta=float(abs(perm_f-default_f).max())))

def write(name, rows):
    with (a.output/name).open("w") as fp:
        writer=csv.DictWriter(fp,fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
        writer.writeheader()
        writer.writerows(rows)

write("neighbor_precision_audit.csv",graph_rows)
for case, structure in structs.items():
    for (size,device),calc in loaded.items():
        pv,start_info=backend.preoptimize(structure)
        n=3
        for rep in range(n):
            t=perf_counter()
            e,f,s=energy_force(calc,pv)
            initial[case,size,device,rep]=(e,f,s)
            raw.append(dict(case=case,size=size,device=device,repeat=rep,atoms=len(pv),energy_eV=e,
                            forces=f.tolist(),stress_eV_per_A3=s.tolist(),wall_s=perf_counter()-t,
                            start_preoptimized=start_info["applied"]))
    for size in ("S","L"):
        if (size,"cuda") not in loaded:
            continue
        for rep in range(3):
            ec,fc,sc=initial[case,size,"cpu",rep]
            eg,fg,sg=initial[case,size,"cuda",rep]
            pair.append(dict(case=case,size=size,repeat=rep,energy_abs_eV_atom=abs(ec-eg)/len(structure),
                             force_max_abs_eV_A=float(abs(fc-fg).max()),stress_max_abs_eV_A3=float(abs(sc-sg).max())))
    for device in ("cpu","cuda"):
        for rep in range(2 if case.startswith("n13_") else 1):
            row,final,calls=trace(case,structure,device,rep)
            records.append(row)
            key=(case,device,rep)
            trajectories[key]=(row,final,calls)
            if final is not None:
                filename=f"{case}.{device}.{rep}"
                final.to(fmt="cif",filename=a.output/(filename+".cif"))
                (a.output/(filename+".json")).write_text(json.dumps(final.as_dict())+"\n")
                np.savez_compressed(a.output/(filename+".npz"),**{k:np.asarray([r[k] for r in calls]) for k in calls[0]} if calls else {})
            write("relax_runs.csv",records)
            print(row,flush=True)
(a.output/"raw_initial.json").write_text(json.dumps(raw,indent=2)+"\n")
write("CPU_GPU_Numerical_Comparison.csv",pair)
comparisons=[]
pairs=[((case,"cpu",0),(case,"cuda",0)) for case in structs]
pairs += [(("n13_b3",d,0),(f"n13_{case}",d,0)) for d in ("cpu","cuda") for case in ("trf_jac","guarded")]
pairs += [((case,d,0),(case,d,1)) for case in structs if case.startswith("n13_") for d in ("cpu","cuda")]
for left,right in pairs:
    r1,s1,t1=trajectories[left]
    r2,s2,t2=trajectories[right]
    if s1 is None or s2 is None:
        comparisons.append(dict(left=str(left),right=str(right),status="FAILED_RELAXATION"))
        continue
    for i,(c1,c2) in enumerate(zip(t1,t2)):
        if c1["position"].shape!=c2["position"].shape:
            break
        if i==0 or i in (1,2,4,8,16,32,64,99):
            comparisons.append(dict(left=str(left),right=str(right),status="PAIRED",force_evaluation=i,
                                    initial_match=matcher.fit(structs[left[0]],structs[right[0]]),
                                    final_match=matcher.fit(s1,s2),final_loose_match=loose.fit(s1,s2),
                                    final_volume_delta=abs(s1.volume-s2.volume),
                                    final_energy_per_atom_delta=abs(r1["energy_per_atom"]-r2["energy_per_atom"]),
                                    position_max_A=float(abs(c1["position"]-c2["position"]).max()),
                                    force_max_eV_A=float(abs(c1["force"]-c2["force"]).max()),
                                    cell_max_A=float(abs(c1["cell"]-c2["cell"]).max())))
write("trajectory_comparison.csv",comparisons)
