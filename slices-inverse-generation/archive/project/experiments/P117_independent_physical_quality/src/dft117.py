"""Stage-bound paired SCF using the locked historical QE and SSSP asset bundle."""
from collections import defaultdict
import csv
from hashlib import md5,sha256
import json
from math import prod
import os
from pathlib import Path
from statistics import median
import sys
import tarfile
from time import monotonic

from io111 import emit,read,save,sha
import numpy as np
from pymatgen.core import Structure

H=Path(__file__).resolve().parents[1]
P12=Path("@EARLY_EXPERIMENTS_ROOT@/20261121_compute-1_mattergpt_p12")
sys.path.insert(0,str(P12/"src"))
import pilot as qe

D=H/"dft"
START=monotonic()
MAX_SECONDS=5400
JOB_SECONDS=900
PRESETS={"L0":(1.20,.30),"L1":(1.20,.22),"L2":(1.44,.22)}
ARCHIVE_NAME="SSSP_1.3.0_PBE_precision"
ARCHIVE_SHA="d91db6b4b3788501d535a5b84ebabf3859ea3e3ac6ea154c4be3718da50f0c85"
ARCHIVE_MD5="fde94756886f32ada7bf597547557eb5"
CATALOG_MD5="1692c5c9ce89e1c7c783f8f0eee0cbfa"

def key(x):
    return sha256(("P117_DFT_panel_1172026|"+x).encode()).hexdigest()

def catalog():
    root=P12/"runtime/downloads"
    a=root/(ARCHIVE_NAME+".tar.gz")
    j=root/(ARCHIVE_NAME+".json")
    b=j.read_bytes()
    assert md5(b).hexdigest()==CATALOG_MD5
    assert sha(a)==ARCHIVE_SHA and md5(a.read_bytes()).hexdigest()==ARCHIVE_MD5
    return a,json.loads(b),j

def prep_qe(archive,meta,elements):
    (D/"runtime/pseudos").mkdir(parents=True)
    (D/"calculations/SCF").mkdir(parents=True)
    (D/"audit").mkdir()
    audited={}
    with tarfile.open(archive,"r:gz") as t:
        members=defaultdict(list)
        for i in t.getmembers():
            if i.isfile():
                members[Path(i.name).name].append(i)
        for e in sorted(elements):
            v=meta[e]
            name=v["filename"]
            assert Path(name).name==name
            member,=members[name]
            with t.extractfile(member) as stream:
                got=stream.read()
            assert md5(got).hexdigest()==v["md5"]
            (D/"runtime/pseudos"/name).write_bytes(got)
            audited[e]=v|dict(sha256=sha256(got).hexdigest(),size=len(got))
    save(D/"audit/pseudos.json",audited)
    qe.ROOT=D
    local=(P12/"runtime/qe/usr/bin/pw.x")
    assert local.is_file() and os.access(local,os.X_OK)
    return audited,qe.select_cores(),local

def work(s,grid,cut):
    return len(s)*s.volume*cut**1.5*prod(grid)

def clocks():
    ref={}
    with (P12/"results/CPU_Cost.csv").open() as f:
        for r in csv.DictReader(f):
            if (r["mode"]!="scf" or r["returncode"]!="0" or r["mpi"]!="8" or "none" not in r["id"]
                  and not r["id"].endswith(("base","120","dense","final"))):
                continue
            loc=P12/r["path"]
            s=Structure.from_dict(read(loc/"input.json"))
            op=read(loc/"metadata.json")
            if op["spin"] in ("parallel","staggered"):
                continue
            ref[r["id"]]=float(r["wall_s"])/work(s,op["grid"],op["cutoff_wfc_Ry"])
    assert ref
    return ref

def setup(rows,meta):
    regular=defaultdict(list)
    diag=[]
    for r in rows:
        if r["pair"]:
            regular[r["pair"]].append(r)
    reason={}
    ok=[]
    for id,b in regular.items():
        assert len(b)==2 and len({r["composition"] for r in b})==1 and len({r["source"] for r in b})==1
        missing=sorted({e for r in b for e in r.get("after_elements",[]) if e not in meta})
        if missing:
            reason[id]="pseudopotential_missing:"+" ".join(missing)
        elif not all(r["status"]=="CONVERGED" for r in b):
            reason[id]="independent_relaxation_pair_not_converged"
        else:
            ok.append(id)
            reason[id]="eligible_not_rostered"
    scope={name:sorted((i for i in ok if regular[i][0]["source"]==name),key=key) for name in ("P115","P116")}
    chosen=scope["P115"][:2]+scope["P116"][:3]
    if len(chosen)<5:
        chosen+=(sorted(set(ok)-set(chosen),key=key))[:5-len(chosen)]
    roster=[r for i in chosen for r in sorted(regular[i],key=lambda z:z["role"])]
    for i in chosen:
        reason[i]="rostered"
    for r in rows:
        if r["pair"]:
            diag.append(dict(id=r["id"],pair=r["pair"],source=r["source"],role=r["role"],
                             reason=reason[r["pair"]],symbols=r.get("after_elements",[])))
    emit(D/"roster_eligibility.csv",diag)
    return chosen,roster,scope

def check_ladders(results):
    relative=[]
    for name,m in results.items():
        for x,y in (("L0","L1"),("L1","L2")):
            a,b=m[x],m[y]
            ce=abs(a["per_atom"]-b["per_atom"])
            cf=float(np.linalg.norm(np.asarray(a["force_eV_A"])-np.asarray(b["force_eV_A"]),axis=1).max())
            cs=float(np.max(np.abs(np.asarray(a["stress_GPa"])-np.asarray(b["stress_GPa"]))))
            relative.append(dict(candidate=name,compare=x+"→"+y,delta_energy_eV_atom=ce,delta_force_eV_A=cf,
                                 delta_stress_GPa=cs,passed=ce<=.010 and cf<=.020 and cs<=.50))
    return relative

def frame(s,tag):
    mult,gap=PRESETS[tag]
    cut=qe.sssp_cutoffs(s,mult)
    grid=qe.grid_at(s,gap)
    return (tag,s,grid,cut,work(s,grid,cut[0]))

def main():
    assert os.environ["CUDA_VISIBLE_DEVICES"]==""
    D.mkdir()
    rows=read(H/"data/result.json")
    arc,meta,index=catalog()
    chosen,roster,scope=setup(rows,meta)
    base=dict(source="P12 archived QE/SSSP Precision",n_eligible=sum(map(len,scope.values())),n_rostered=len(roster),
              catalog_entries=len(meta),catalog_sha=sha(index),archive_sha=sha(arc),budget_rank_s=8*MAX_SECONDS,
              stage_wall_cap_s=MAX_SECONDS,job_cap_s=JOB_SECONDS)
    all_runs=[]
    science="BLOCKED"
    why="eligible DFT roster below five paired cases"
    predicted=None
    calibrated=None
    technical=[]
    high={}
    try:
        if len(chosen)==5:
            elements={e for r in roster for e in r["after_elements"]}
            audited,cores,binary=prep_qe(arc,meta,elements)
            estimates=clocks()
            base.update(executable_sha=sha(binary),executable=str(binary),cores=cores,pseudos=audited,
                        historical_cpu_rate_min=min(estimates.values()),historical_cpu_rate_median=median(estimates.values()),
                        historical_cpu_rate_max=max(estimates.values()),source_rates=estimates)
            plan={}
            for r in roster:
                p=H/r["relaxed_cif"]
                assert sha(p)==r["relaxed_sha256"]
                s=Structure.from_file(p,primitive=False)
                plan[r["id"]]={tag:frame(s,tag) for tag in PRESETS}
            pilot_pair=min(chosen,key=lambda p:(sum(plan[r["id"]]["L2"][-1] for r in roster if r["pair"]==p),key(p)))
            pilot=[r for r in roster if r["pair"]==pilot_pair]
            remainder=[r for r in roster if r["pair"]!=pilot_pair]
            variants=[(r,plan[r["id"]][tag]) for tag in PRESETS for r in pilot]+[(r,plan[r["id"]]["L2"]) for r in remainder]
            predicted=[sum(q[-1] for r,q in variants)*x for x in (min(estimates.values()),median(estimates.values()),max(estimates.values()))]
            plan_rows=[dict(id=r["id"],pair=r["pair"],source=r["source"],role=r["role"],formula=s.composition.reduced_formula,
                         sites=len(s),input_cif=r["relaxed_cif"],input_sha=r["relaxed_sha256"],preset=tag,grid=grid,cut_Ry=cut,work=unit)
                         for r,(tag,s,grid,cut,unit) in variants]
            emit(D/"dft_plan.csv",plan_rows)
            scale=median(estimates.values())
            save(D/"launch_lock.json",base|dict(plan_sha=sha(D/"dft_plan.csv"),
                 protocol_sha=sha(H/"P117_DFT_Protocol.md"),pilot_pair=pilot_pair,
                 planned_jobs=len(variants),projected_wall_s=predicted))
            why="technical SCF ladder failed or exceeded a hard limit"
            tech=defaultdict(dict)
            for j,(r,(tag,s,grid,cut,unit)) in enumerate(variants):
                if j==6:
                    technical=check_ladders(tech)
                    save(D/"technical_agreement.json",technical)
                    if not all(k["passed"] for k in technical):
                        why="fixed cutoff/k-point agreement gate failed"
                        break
                    ratios=[x["wall_s"]/x["work"] for x in all_runs if x["preset"]=="L2"]
                    calibrated=max(max(ratios),scale)*1.35*sum(q[-1] for rr,q in variants[j:])
                    if monotonic()-START+calibrated>=MAX_SECONDS:
                        why="calibrated cost with 35% headroom exceeds remaining wall budget"
                        break
                remaining=MAX_SECONDS-(monotonic()-START)
                if remaining<20:
                    why="stage wall deadline reached"
                    break
                st,path=qe.run_job(r["id"],tag,s,"scf",grid,cut,"none",cores,
                                  timeout=min(JOB_SECONDS,remaining-12))
                fields={k:st.get(k) for k in ("wall_s","cpu_core_h","max_force_eV_A","max_abs_stress_GPa","total_energy_eV",
                       "stress_GPa","force_eV_A","peak_aggregate_rss_MiB_sampled","scf_final_iterations","returncode","timed_out")}
                good=bool(st["pass_execution"] and all(fields[k] is not None for k in ("total_energy_eV","force_eV_A","stress_GPa"))
                     and np.isfinite(fields["total_energy_eV"]) and all(np.isfinite(fields[k]).all() for k in ("stress_GPa","force_eV_A")))
                z=dict(id=r["id"],source=r["source"],pair=r["pair"],role=r["role"],preset=tag,success=good,work=unit,
                       path=str(path.relative_to(H)),input_cif=r["relaxed_cif"],input_sha=r["relaxed_sha256"],
                       status_sha=sha(path/"status.json"),grid=grid,cut_Ry=cut,**fields)
                if good:
                    z["per_atom"]=z["total_energy_eV"]/len(s)
                    if tag=="L2":
                        high[r["id"]]=z
                all_runs.append(z)
                if j<6:
                    tech[r["id"]][tag]=z
                if not good:
                    why=f"nonconverged or failed SCF {r['id']} {tag}"
                    break
            else:
                science="PASS"
                why="all ten SCFs passed fixed numerical and cost contract"
    except (OSError,ValueError,AssertionError,RuntimeError,KeyError,TypeError) as exc:
        why=f"{type(exc).__name__}: {exc}"
    completed=[]
    for r in roster:
        x=high.get(r["id"])
        completed.append(dict(id=r["id"],source=r["source"],pair=r["pair"],role=r["role"],composition=r["composition"],
             status=("CONVERGED_L2" if x else ("SCF_FAILED_OR_NO_L2" if any(y["id"]==r["id"] for y in all_runs) else "NOT_RUN")),
             input_sha=r["relaxed_sha256"],energy_eV_atom=x["per_atom"] if x else None,
             MaxF_eV_A=x["max_force_eV_A"] if x else None,stress_max_GPa=x["max_abs_stress_GPa"] if x else None,
             path=x["path"] if x else None))
    if completed:
        emit(H/"P117_DFT_Results.csv",completed)
    else:
        emit(H/"P117_DFT_Results.csv",[dict(id=r["id"],source=r["source"],role=r["role"],pair=r["pair"],
                                             status="NO_RUN",reason=why) for r in rows])
    if all_runs:
        emit(D/"all_SCF_runs.csv",all_runs)
    complete_groups=defaultdict(dict)
    for x in high.values():
        complete_groups[x["pair"]][x["role"]]=x
    paired=[]
    for pid,v in complete_groups.items():
        if set(v)!={"D2","D4"}:
            continue
        derived=v["D4"]["per_atom"]-v["D2"]["per_atom"]
        paired.append(dict(pair=pid,D4_minus_D2_eV_atom=derived,source=v["D2"]["source"]))
    if paired:
        emit(D/"paired_scf.csv",paired)
    status=base|dict(status=science,reason=why,piloted_scf_runs=len(all_runs),accepted_L2=len(high),
           accepted_pairs=len(paired),wall_s=monotonic()-START,actual_CPU_h=sum(z["cpu_core_h"] or 0 for z in all_runs),
           unmetered_runs=sum(z["cpu_core_h"] is None for z in all_runs),historical_wall_s_scenario=predicted,
           projected_remaining_s_with_headroom=calibrated,technical_comparisons=technical,
           gpu_h=0,paired_scf=paired)
    save(H/"manifests/dft_decision.json",status)
    print({k:status[k] for k in ("status","reason","piloted_scf_runs","accepted_pairs","wall_s","actual_CPU_h")},flush=True)

if __name__=="__main__":
    main()
