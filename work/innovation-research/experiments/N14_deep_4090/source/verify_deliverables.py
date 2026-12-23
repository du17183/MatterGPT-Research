"""Verify the primary denominators, manifests, link targets and frozen lock."""
from pathlib import Path
from hashlib import sha256
import ast
import csv
import json
import re
import sys

lab=Path(sys.argv[1])
def csvs(name):
    with (lab/name).open() as h:
        return list(csv.DictReader(h))

lock=json.loads((lab/"confirmation/execution_lock.json").read_text())
expected=lock["n"]*len(lock["arms"])
proof={
 "N14_Mechanism_Inventory.csv":17,
 "N14_A_H_Pilot_Results.csv":8,
 "N14_A_H_Decision_Matrix.csv":8,
 "datasets/Confirmation_Data_Manifest.csv":lock["n"],
 "development/strong/Raw_P96_Arms.csv":40*11,
 "development/mechanisms/Raw_P96_Arms.csv":20*15,
 "development/full_learning/Raw_P96_Arms.csv":12*7,
 "confirmation/Raw_P96_Arms.csv":expected,
 "Counterfactual_State_Manifest.csv":2341,
 "models/training_metrics.csv":30,
 "models/inference_devices.csv":6,
}
for name,n in proof.items():
    count=len(csvs(name))
    assert count==n,(name,count,n)
med=csvs("Independent_Confirmation_Results.csv")
r=next(r for r in med if r["arm"]==lock["new_arm"] and r["control"]=="b3")
assert int(r["n"])==lock["n"]
assert (lab/"confirmation/Proxy_Paired_Deltas.csv").is_file()
for name in ("N14_Source_Audit.md","N14_Performance_Bottleneck_Report.md","N13_Structure_Mismatch_Analysis.md",
   "N15_Block_Coupling_Analysis.md","Learning_Controller_Training_Report.md","Learning_Controller_Closed_Loop_Report.md",
   "Full_P96_Performance_Report.md","Geometry_Quality_Guard_Report.md","Full_Pipeline_Performance_Report.md",
   "Independent_Confirmation_Protocol.md","N14_Research_Total_Table.md","Final_Second_Innovation_Decision.md","Proposed_Thesis_Chapter4.md"):
    assert (lab/name).stat().st_size>150
for item in ("prior_solver_sources.sha256","../confirmation/execution_lock.sha256"):
    for line in (lab/"environment"/item).read_text().splitlines():
        digest,relative=line.split("  ",1)
        target=lab/relative
        assert sha256(target.read_bytes()).hexdigest()==digest,relative
for doc in (*lab.glob("*.md"),*(lab/"datasets").glob("*.md")):
    for link in re.findall(r"\]\(([^():]+)\)",doc.read_text()):
        if link=="SHA256SUMS" and not (doc.parent/link).exists():
            continue
        assert (doc.parent/link).exists(),(doc.name,link)
for script in (lab/"source").glob("*.py"):
    ast.parse(script.read_bytes(),filename=str(script),feature_version=(3,10))
for stage in ("b3","deep_trf_slots"):
    root=lab/"system"/stage/"baselines/pipeline/pipeline_result.json"
    payload=json.loads(root.read_text())
    assert payload["candidates"]==8 and len(payload["selected_ids"])==3
    assert payload["unique_reasonable"]<=payload["reasonable_cifs"]<=8
stats=json.loads((lab/"environment/Run_Accounting.json").read_text())
assert stats["external_complete"] and stats["gpu_reserved_s"]<24*3600 and stats["n_external"]==lock["n"]
print("Verified",len(proof),"row-count contracts, frozen and external lock hashes, linked reports, and eight-request pipelines.")
