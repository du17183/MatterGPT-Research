from pathlib import Path
from p400_common import OUT, EX, key, put, read, sha, table
from common_s01 import input_comp, ELEMENTS
import re

old=EX/"P396_P400_final_second_contribution_validation"
p352=EX/"P348_P352_structure_aware_differentiation"
assets=[
    old/"P400_README.md", old/"P400_Paired_Effects.csv",
    old/"P400_Objective_Counter_Analysis.md", old/"P400_Maxfun_Semantics.md",
    old/"P400_Maxfun_Counterexample_Analysis.md", old/"P400_Thesis_Contribution_Definition.md",
    old/"P400_B_Ablation_Results.csv", old/"P400_B_Strong_Baseline_Results.csv",
    old/"P400_B_Independent_Results.csv", old/"P400_Thesis_Recommendation.md",
    old/"src/objective_budget.py", old/"src/objective_budget_lean.py",
    *sorted((old/"manifests/original_sources").glob("*.py")),
    p352/"src/derivatives.py",p352/"src/batch_reduce.c",p352/"build/batch_reduce.so",
    EX/"P363_P370_historical_reassessment/src/ordered_fd.py",
    EX/"P363_P370_historical_reassessment/src/fd_tiling.py",
    EX/"P363_P370_historical_reassessment/src/p96_worker.py",
    EX/"P363_P370_historical_reassessment/P370_Ordered_FD_Results.csv",
    EX/"P314_P337_p96_reconstruction_optimization/src/algebra.py",
    EX/"P96_component_aware_backend_repair/src/reconstruction_backend.py",
]
sources=[
    (p352/"manifests/p351_run_lock.json","roster","raw"),
    (p352/"manifests/reserved64.json",None,"raw"),
    (old/"manifests/p397_jobs.json",None,"raw"),
    (old/"manifests/p397_historical64.json",None,"raw"),
    (old/"manifests/b_new_holdout.json",None,"raw"),
    (old/"manifests/limit_jobs.json",None,"raw"),
    (old/"manifests/c_inputs.json",None,"slices"),
    (EX/"P381_P386_workload_aware_heterogeneous_scheduling/manifests/benchmark_roster.json",None,"raw"),
    (EX/"P387_P395_algorithm_combination_discovery/manifests/panel.json","flatten","slices"),
]
seen=set()
exclusion=[]
for path,sub,field in sources:
    rows=read(path)
    if sub=="flatten":
        rows=[r for panel in rows.values() for r in panel]
    elif sub:
        rows=rows[sub]
    groups={input_comp(r[field]) for r in rows if r.get(field)}
    seen.update(groups)
    exclusion.append(dict(path=str(path),sha256=sha(path),rows=len(rows),composition_groups=len(groups)))
f=EX/"P116_independent_target_generalization/data/test/generated.json"
assets.append(f)
assert sha(f)=="dc65f5f38b231630228e4ea22da3904f6943dfec18a74199b5905c1ca4f870ad"
valid=[r for r in read(f) if r["policy"]=="C2" and r["training_seed"] in (9301,9302,9303)
       and r["terminal"]=="EOS_FINISHED" and r["readout_status"]=="OK" and r["slices"]]
groups={}
for r in sorted(valid,key=lambda x:key("P401-406/v1/"+x["record_id"])):
    comp=input_comp(r["slices"])
    if comp in seen or comp in groups:
        continue
    groups[comp]=dict(id=r["record_id"],raw=r["slices"],seed=r["reconstruction_seed"],target=r["target_id"],
                      checkpoint=r["training_seed"],composition=comp,eligible=True,raw_sha=key(r["slices"]),
                      atoms=sum(x in ELEMENTS for x in r["slices"].split()[:next(i for i,t in enumerate(r["slices"].split()) if t.isdecimal())]),
                      tokens=len(r["slices"].split()))
all_jobs=list(groups.values())
assert len(all_jobs)>=54, len(all_jobs)
for name,jobs in (("development",all_jobs[:24]),("independent",all_jobs[24:88])):
    put(OUT/"manifests"/f"{name}.json",jobs)
    print(name,len(jobs))
table(OUT/"manifests/exclusion_sources.csv",exclusion)
table(OUT/"manifests/source_lock.csv",[dict(path=str(p),sha256=sha(p)) for p in assets])
put(OUT/"manifests/roster_inventory.json",dict(screened=len(valid),historical_excluded_groups=len(seen),eligible_groups=len(groups), gpu_h=0))
