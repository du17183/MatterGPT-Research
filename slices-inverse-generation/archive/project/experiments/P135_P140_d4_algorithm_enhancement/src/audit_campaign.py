"""Sparse physical evidence, historical method overlap, and condition-label eligibility."""
from collections import Counter,defaultdict
from itertools import combinations
from pathlib import Path
from time import perf_counter
import gzip
import json
import math

import numpy as np
from scipy.stats import spearmanr

from shared import ROOT,EXP,DATA,DIRS,arm,read,csv_read,csv_write,dump,sha,textsha
from pools import comp_key

HISTORY={
    17:("condition","Cross-Attention"),21:("condition","RBF"),22:("condition","EOS curriculum"),
    28:("rank/generate","FUDGE / MBR"),29:("augment","REVA / CFG"),31:("select/preference","DPP / DPO"),
    34:("RL/search","MAP-Elites / GRPO"),40:("condition","condition response"),42:("condition","same composition identifiability"),
    69:("generate","CADD / DBS"),70:("generate","C2 diversity"),71:("select","E3 duplicate diagnosis"),
    76:("condition","BSP"),82:("condition","large supervised"),83:("MTP","parallel K2"),
    93:("PRA/MTP","PRA-K2"),95:("quality","attribute bottleneck"),97:("PRA/MTP","multi-target"),
    104:("representation","equivalent views"),106:("search","architecture ledger"),111:("select","D4"),
    112:("select/REVA","D4 and REVA"),113:("PRA/MTP/select","PRA-K2-D4"),114:("MTP/select","C2-K2"),
    115:("select","integrated D4"),116:("select","independent target"),117:("quality","physical"),
    118:("select","ablation"),119:("registry","thesis"),120:("quality","PGE operation"),
    128:("registry","P134 geometry methods")}
KEYWORDS=("MTP","PRA","REVA","FUDGE","MBR","DPO","GRPO","条件","不确定","多样","集合","排序","奖励","后训练","选择","反事实")


def history():
    output=[]
    for x in sorted(EXP.iterdir()):
        if not x.is_dir() or x==ROOT:
            continue
        files=[p for parent in (x,x/"reports",x/"manifests") if parent.is_dir() for p in parent.iterdir()
               if p.is_file() and any(n in p.name.lower() for n in ("decision","registry","ranking","directions","status","outcomes")) and p.suffix in (".md",".csv",".tsv",".json")]
        match=None
        for j,t in HISTORY.items():
            if x.name.startswith(f"P{j}_"):match=t
        for p in sorted(files):
            source=p.read_text(errors="replace")
            hit=[k for k in KEYWORDS if k.lower() in source.lower()]
            if hit or match:
                lines=[l.strip() for l in source.splitlines() if l.strip() and ("STOP" in l or "CONDITIONAL GO" in l or "NO-GO" in l)][:2]
                output.append(dict(phase=x.name,topic=match,keywords=hit,path=str(p),sha256=sha(p),frozen_status_lines=lines))
    csv_write(DATA/"history_overlap.csv",output)
    print("history",len(output),flush=True)


def safe_float(x):
    try:y=float(x)
    except (ValueError,TypeError):return None
    return y if math.isfinite(y) else None


def physical():
    p=DIRS[117]
    records=csv_read(p/"P117_Relaxation_Results.csv")
    pairs=csv_read(p/"data/paired_quality.csv")
    outcomes={}
    for r in records:
        keys=["before_Fmax_eV_A","after_Fmax_eV_A","P0_error","after_E_eV_atom","before_E_eV_atom"]
        usable={k:safe_float(r[k]) for k in keys}
        before=p/r["cif"]
        assert before.is_file() and sha(before)==r["cif_sha256"], r["id"]
        if r["relaxed_cif"]:
            after=Path(r["relaxed_cif"])
            if not after.is_absolute():after=p/after
            assert after.is_file() and sha(after)==r["relaxed_sha256"],r["id"]
        outcomes[r["id"]]=r | usable | {"converged_bool":r["converged"]=="True"}
    groups={comp_key(r["composition"]) for r in records}
    finite=[r for r in outcomes.values() if r["P0_error"] is not None and r["before_Fmax_eV_A"] is not None]
    rho=lambda a,b: float(spearmanr(a,b).statistic)
    d={}
    for name in ("P0_error","before_Fmax_eV_A"):
        a=np.array([r[name] for r in finite])
        b=np.array([r["converged_bool"] for r in finite])
        stat=rho(a,b)
        d[name]=dict(n=len(a),spearman_vs_converged=stat,risk_direction="larger input means lower convergence if correlation negative")
    v={"n":len(records),"composition_groups":len(groups),"n_pairs":len(pairs),
       "n_common_converged":sum(x["paired_converged"]=="True" for x in pairs),
       "all_converged":sum(x["converged_bool"] for x in outcomes.values()),
       "risk_descriptives":d,"p117_sha":sha(p/"P117_Relaxation_Results.csv"),"cif_identity_check":"PASS",
       "physics_archive_scope":"P117 MatterSim; different from NequIP/ALIGNN proxies, new force or energy inference not executed"}
    # Compare by composition after leaving all same-composition material out of fit.
    d0=np.array([[r["P0_error"], math.log1p(max(0.,r["before_Fmax_eV_A"]))] for r in finite])
    y=np.array([r["converged_bool"] for r in finite],float)
    h=[comp_key(r["composition"]) for r in finite]
    probes=[]
    for i in range(len(y)):
        tr=np.array([k!=h[i] for k in h])
        s=1+d0[tr].std(0)
        z=(d0[tr]-d0[tr].mean(0))/s
        weights=np.linalg.solve(z.T@z+2*np.eye(2),z.T@(y[tr]-y[tr].mean()))
        pred=float(np.clip(y[tr].mean()+((d0[i]-d0[tr].mean(0))/s)@weights,0,1))
        probes.append(dict(id=finite[i]["id"],group=h[i],converged=bool(y[i]),base=float(y[tr].mean()),two_feature=pred))
    csv_write(arm(403)/"heldout_risk_scores.csv",probes)
    v["diagnostic_only"]=True
    v["brier_intercept"]=float(np.mean([(r["base"]-r["converged"])**2 for r in probes]))
    v["brier_two_feature"]=float(np.mean([(r["two_feature"]-r["converged"])**2 for r in probes]))
    csv_write(arm(404)/"physical_same_composition_pairs.csv",pairs)
    dump(DATA/"physical_audit.json",v)
    for n,reason in [(403,"稀疏的 D2/D4 选后物理标签，缺少整池风险覆盖和可部署的独立校准"),
                     (404,"共同收敛的同组成配对达不到预注册的 40 对，学习型距离 NOT_RUN")]:
        dump(arm(n)/"result.json",dict(direction=n,status="STOP",gate1=False,gate2=False,training="NOT_RUN",
            n=len(pairs) if n==404 else len(records),reason=reason,observations=v))
    print("physical",v,flush=True)


def target_labels():
    p=next(EXP.glob("P26_*"))/"reports"
    rows={}
    for f in sorted(p.glob("P26_dataset_*_manifest.csv")):
        for r in csv_read(f):
            if "CIF_SHA256" not in r or "Formation_Energy_eV_per_atom" not in r:
                break
            h=r["CIF_SHA256"]
            prop=(r["Formation_Energy_eV_per_atom"],r["Band_Gap_eV"])
            if h and r["SLICES"] and all(safe_float(x) is not None for x in prop):
                old=rows.get(h)
                if old is None:
                    rows[h]=r
                elif any(abs(float(a)-float(b))>1e-7 for a,b in zip(prop,(old["Formation_Energy_eV_per_atom"],old["Band_Gap_eV"]),strict=True)):
                    rows[h]=old|{"conflict":"TRUE"}
    sup=next(EXP.glob("P81_*"))/"manifests/P81_supervised_data_manifest.csv"
    sup_count=0
    for r in csv_read(sup):
        if r["admitted_train"]!="True" or not (r["slices"] and r["original_cif_sha256"]):continue
        if any(safe_float(r[k]) is None for k in ("formation_energy_per_atom","band_gap")):continue
        sup_count+=1
        h=r["original_cif_sha256"]
        if h in rows:continue
        # A CDVAE snapshot can verify provenance; its individual run protocol is not supplied.
        rows[h]=dict(CIF_SHA256=h,SLICES=r["slices"],Composition=r["composition"],Crystal_System=r["crystal_system"],
                     Formation_Energy_eV_per_atom=r["formation_energy_per_atom"],Band_Gap_eV=r["band_gap"],
                     Split=r["source_split"],Dataset_Version=r["source_version"],Property_Source=r["label_provenance"],
                     Calculation_Method=r["calculation_protocol"],Eligible_Method_Strict="False")
    groups=defaultdict(list)
    strict_count=0
    for r in rows.values():
        if r.get("conflict") or not r["Composition"]:continue
        words=r["Composition"]
        if ":" in words:
            k=comp_key(words)
        else:
            # ASE/Pymatgen parser only on source labels. No predictors.
            from pymatgen.core import Composition
            k=Composition(words).reduced_formula
        groups[k,r["Crystal_System"]].append(r)
        strict_count+=bool(r["Eligible_Method_Strict"].lower() in ("true","yes","1"))
    records=[]
    for g,all_ in groups.items():
        for a,b in combinations(all_,2):
            if a["CIF_SHA256"]==b["CIF_SHA256"]:continue
            dz=abs(float(a["Formation_Energy_eV_per_atom"])-float(b["Formation_Energy_eV_per_atom"]))
            dg=abs(float(a["Band_Gap_eV"])-float(b["Band_Gap_eV"]))
            if dz<.35 and dg<.50:continue
            explicit=all(r["Eligible_Method_Strict"].lower() in ("true","yes","1") and r["Calculation_Method"].lower() not in ("","unknown","unavailable","not reported") for r in (a,b))
            same=explicit and a["Calculation_Method"]==b["Calculation_Method"] and a["Dataset_Version"]==b["Dataset_Version"] and a["Property_Source"]==b["Property_Source"]
            records.append(dict(group=g[0],system=g[1],a=a["CIF_SHA256"],b=b["CIF_SHA256"],eform_gap=dz,bandgap_gap=dg,
                same_snapshot=a["Dataset_Version"]==b["Dataset_Version"],verified_protocol=bool(same),
                labels=[a["Property_Source"],b["Property_Source"]],a_split=a["Split"],b_split=b["Split"]))
    if records:csv_write(arm(408)/"same_composition_property_pairs.csv",records)
    verified={x["group"] for x in records if x["verified_protocol"]}
    z=dict(n_sources=len(rows),P81_admitted_rows=sup_count,P81_manifest_sha=sha(sup),eligible_method_strict=strict_count,with_both_properties=len(rows),
           candidate_pairs=len(records),candidate_groups=len({r["group"] for r in records}),verified_protocol_groups=len(verified),
           max_abs_formation_threshold=.35,max_abs_gap_threshold=.50,identity_fields_reviewed=["CIF_SHA256","SLICES","Split","Composition","Property_Source","Calculation_Method"])
    dump(arm(408)/"data_admission.json",z)
    print("property",z,flush=True)


if __name__=="__main__":
    history()
    physical()
    target_labels()
