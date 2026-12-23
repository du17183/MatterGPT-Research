"""Deterministically register independently grouped P96 control cohorts."""
import csv
import hashlib
import json
from pathlib import Path
from collections import Counter
import sys

ref,prior,lab=map(Path,sys.argv[1:])
def load(path):
    with path.open() as f:
        return list(csv.DictReader(f))
audit=load(prior/"Data_Split_Overlap_Audit.csv")
external=json.loads((prior/"confirmation/external_geometry_queue.local.json").read_text())
exclude_composition={r["composition"] for r in external}
exclude_family={r["quotient_family"] for r in external}
prior_dev=json.loads((prior/"datasets/development_queue.local.json").read_text())
previous_lm=json.loads((prior/"pilot/lm/cohort_sha.json").read_text())["development"]
for r in prior_dev:
    exclude_composition.add(r["composition"])
    exclude_family.add(r["screening_family"])
for r in audit:
    if r["raw_sha256"] in set(previous_lm):
        exclude_composition.add(r["composition"])
        exclude_family.add(r["screening_family"])
formal=set(json.loads((prior/"datasets/historical_formal_composition_hashes.json").read_text()))
old_data=ref/"recovery_assets/restored/data/splits"
source={s:load(old_data/f"{s}.csv") for s in ("train","val")}
selection=[]
assignments=[("D_dev","development",40),("D_cal","calibration",16),("D_train","training",92),
             ("D_branch_pool","training",24)]
for label,role,count in assignments:
    candidates=[r for r in audit if r["role"]==role and 3<=int(r["atoms"])<=18 and not r["historical_formal"]]
    if label=="D_branch_pool":
        candidates=[r for r in candidates if int(r["atoms"])>=10]
    rank=lambda r:hashlib.sha256(f"N14_DEEP_P466:{label}:{r['raw_sha256']}".encode()).hexdigest()
    chosen=[]
    for r in sorted(candidates,key=rank):
        c=r["composition"]
        family=r["screening_family"]
        if c in exclude_composition or family in exclude_family or hashlib.sha256(c.encode()).hexdigest() in formal:
            continue
        raw=source[r["split"]][int(r["index"])]["SLICES"].strip()
        assert hashlib.sha256(raw.encode()).hexdigest()==r["raw_sha256"]
        exclude_composition.add(c)
        exclude_family.add(family)
        chosen.append(dict(request_id=f"P466-{label}-{r['structure_group']}",slices=raw,reconstruction_seed=466000+len(selection)+len(chosen),
             status="EOS",native_parse=True,composition=c,source_cif_group=r["structure_group"],identity_sha256=r["raw_sha256"],
             quotient_family=family,atoms=int(r["atoms"]),split=label,
             source=r["data_source"],source_row=int(r["index"])))
        if len(chosen)==count:
            break
    selection+=chosen
    (lab/"datasets"/f"{label}.local.json").write_text(json.dumps(chosen,indent=2)+"\n")
assert len(set(r["composition"] for r in selection))==len(selection)
assert len(set(r["quotient_family"] for r in selection))==len(selection)
(lab/"datasets"/"all_development.local.json").write_text(json.dumps(selection,indent=2)+"\n")
with (lab/"Learning_Controller_Dataset_Manifest.csv").open("w") as f:
    fields=[k for k in selection[0] if k!="slices"]+["train_controller_allowed","select_policy_allowed"]
    w=csv.DictWriter(f,fields)
    w.writeheader()
    for r in selection:
        x={k:v for k,v in r.items() if k!="slices"}
        w.writerow(dict(x,train_controller_allowed=r["split"]=="D_train",select_policy_allowed=r["split"]=="D_dev"))
print(dict(Counter(r["split"] for r in selection)))
