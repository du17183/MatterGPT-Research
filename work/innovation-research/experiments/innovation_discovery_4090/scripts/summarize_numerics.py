"""Build paired P96 effect and quality summaries at the composition level."""
from collections import Counter
from pathlib import Path
import csv
import json
import sys
import numpy as np
from pymatgen.analysis.structure_matcher import StructureMatcher
from pymatgen.core import Structure

e=Path(sys.argv[1])
matcher=StructureMatcher(ltol=.2,stol=.3,angle_tol=5,primitive_cell=True,scale=True,attempt_supercell=False)
def read_time(file):
    if not file.is_file():
        return None,None,999
    terms=file.read_text().splitlines()
    if not terms:
        return None,None,999
    wall,user,system,code=terms[-1].split(",")
    return float(wall),float(user)+float(system),int(code)
def save(path,rows):
    with path.open("w") as f:
        writer=csv.DictWriter(f,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

comparisons={"pilot":["native","trf_fd","trf_jac","guarded","periodic","broyden","schur","uncoupled"],
             "development":["trf_jac","guarded","broyden","schur"],
             "confirmation":["hard_b3","trf_jac","guarded","periodic","broyden"]}
data={}
for phase,arms in comparisons.items():
    parent=e/phase/("p96" if phase=="confirmation" else "numerics")
    by={}
    for timefile in sorted(parent.glob("*.time")):
        label=timefile.stem
        folder=parent/label
        receipt=folder/"receipt.json"
        cold,cpu,code=read_time(timefile)
        if cold is None:
            continue
        target,arm=label.split("-",1)
        r=json.loads(receipt.read_text()) if receipt.is_file() else {}
        result=r.get("result",{})
        stage=(r.get("stages") or [{}])[0]
        matching=stage.get("fallback_b3",stage)
        rawwall=result.get("wall_s",cold)
        net=max(0.,rawwall-stage.get("parity_probe_wall_s",0))
        diag=result.get("diagnostics",{})
        geometry=diag.get("geometry",{})
        by[target,arm]=dict(
            stage=phase,case=r.get("case",target),label=target,arm=arm,composition=r.get("input_composition",""),
            status=result.get("status",f"WORKER_EXIT_{code}"),code=code,cold_wall_s=cold,
            complete_p96_adjusted_wall_s=net,complete_p96_observed_wall_s=rawwall,python_worker_cpu_s=cpu,
            solver_s=stage.get("hook_solver_wall_s"),residual_checks=stage.get("residual_consistency_points"),
            residual_relative_err=stage.get("residual_max_relative_error"),
            derivative_rel_err=stage.get("directional_jacobian_relative_error"),
            f_end=matching.get("f_end"),retained_proposed_f_end=stage.get("f_end"),
            physical_evaluations=matching.get("physical_scalar_evaluations"),
            residual_calls=stage.get("residual_calls"),jacobian_calls=stage.get("jacobian_calls"),
            num_branch_changes=stage.get("branch_changes"),optimizer_success=stage.get("success"),
            active_repulsions=stage.get("active_pairs_initial"),
            fallback=bool(stage.get("fallback")),graph_sha=result.get("graph_cert_sha256"),
            relax_converged=diag.get("relax_converged"),cif=result.get("cif"),
            min_periodic_distance=geometry.get("minimum_periodic_distance_A"),
            volume_per_atom=geometry.get("volume_per_atom_A3"),
            lattice_condition=geometry.get("lattice_condition"),
            nvar=stage.get("nvar"),nresidual=stage.get("residual_count"))
    if not by:
        continue
    save(e/phase/"Numerical_Raw_Arms.csv",list(by.values()))
    evaluated=[]
    detailed=[]
    pairs=[(candidate,"b3") for candidate in arms]
    if "trf_jac" in arms:
        pairs.append(("guarded","trf_jac"))
    if "periodic" in arms:
        pairs.append(("broyden","periodic"))
    if phase=="confirmation":
        pairs.extend((arm,"hard_b3") for arm in ("guarded","broyden"))
    for candidate,control in pairs:
        rows=[]
        for label in sorted({k[0] for k in by}):
            base=by.get((label,control))
            a=by.get((label,candidate))
            if not (base and a):
                continue
            match=None
            if base["cif"] and a["cif"]:
                s1=Structure.from_file(base["cif"])
                s2=Structure.from_file(a["cif"])
                match=bool(matcher.fit(s1,s2) and matcher.fit(s2,s1))
            same_topo=base["graph_sha"]==a["graph_sha"] if base["graph_sha"] and a["graph_sha"] else None
            bad_objective=None
            if base["f_end"] is not None and a["f_end"] is not None:
                bad_objective=a["f_end"]>base["f_end"]+max(.01*abs(base["f_end"]),1e-8)
            observed=dict(phase=phase,case=a["case"],composition=a["composition"],arm=candidate,control=control,
                baseline_status=base["status"],candidate_status=a["status"],baseline_s=base["complete_p96_adjusted_wall_s"],
                candidate_s=a["complete_p96_adjusted_wall_s"],baseline_cold_s=base["cold_wall_s"],candidate_cold_s=a["cold_wall_s"],
                baseline_objective=base["f_end"],candidate_objective=a["f_end"],bad_objective=bad_objective,
                input_graph_same=same_topo,structure_match=match,baseline_relax=base["relax_converged"],candidate_relax=a["relax_converged"],
                baseline_min_distance=base["min_periodic_distance"],candidate_min_distance=a["min_periodic_distance"],
                candidate_fallback=a["fallback"],candidate_branch_changes=a["num_branch_changes"],
                baseline_jac_calls=base["jacobian_calls"],candidate_jac_calls=a["jacobian_calls"])
            rows.append(observed)
            detailed.append(observed)
        if not rows:
            continue
        b=np.array([r["baseline_s"] for r in rows])
        a=np.array([r["candidate_s"] for r in rows])
        rng=np.random.default_rng(4462026)
        indices=rng.integers(0,len(b),size=(20000,len(b)))
        idx=1.-a[indices].sum(-1)/np.maximum(b[indices].sum(-1),1e-10)
        lower,upper=np.quantile(idx,[.025,.975])
        vals=dict(phase=phase,arm=candidate,control=control,n=len(rows),p96_speedup=1-a.sum()/max(b.sum(),1e-10),
                  ci_low=lower,ci_high=upper,cold_speedup=1-sum(r["candidate_cold_s"] for r in rows)/sum(r["baseline_cold_s"] for r in rows),
                  control_reasonable=sum(r["baseline_status"]=="UNIQUE_CIF" for r in rows),
                  candidate_reasonable=sum(r["candidate_status"]=="UNIQUE_CIF" for r in rows),
                  unique_loss=sum(r["baseline_status"]=="UNIQUE_CIF" and r["candidate_status"]!="UNIQUE_CIF" for r in rows),
                  structure_matches=sum(r["structure_match"] is True for r in rows),
                  structure_matches_n=sum(r["structure_match"] is not None for r in rows),
                  worse_obj=sum(r["bad_objective"] is True for r in rows),compared_obj=sum(r["bad_objective"] is not None for r in rows),
                  input_graph_conflicts=sum(r["input_graph_same"] is False for r in rows),
                  fallback_n=sum(r["candidate_fallback"] for r in rows),
                  branch_changes=sum(r["candidate_branch_changes"] or 0 for r in rows),
                  candidate_cpu_s=sum(by[r["label"],candidate]["python_worker_cpu_s"] for r in by.values()
                                      if r["arm"]==candidate and (r["label"],control) in by))
        evaluated.append(vals)
    if evaluated:
        save(e/phase/"Numerical_Paired_Comparison.csv",evaluated)
        save(e/phase/"Numerical_Paired_Rows.csv",detailed)
        print(phase)
        for v in evaluated:
            print(f"{v['arm']} v {v['control']} n={v['n']} {v['p96_speedup']:+.2%} [{v['ci_low']:+.2%},{v['ci_high']:+.2%}] reasonable {v['candidate_reasonable']}/{v['control_reasonable']} match {v['structure_matches']}/{v['structure_matches_n']} obj {v['worse_obj']} branches {v['branch_changes']} fallback {v['fallback_n']}")
