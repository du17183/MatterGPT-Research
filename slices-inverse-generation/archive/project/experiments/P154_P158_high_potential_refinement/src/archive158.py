"""Write/recheck identities, required files and accounting without reading Final."""
import os
from pathlib import Path
import platform
import sys
import importlib.metadata
from core158 import ROOT, DATA, MAN, P, P153, SEC, INIT, EXP, read, save, sha, table

required_md=("Historical_Audit","Literature_Review","Algorithm_Design","Experiment_Protocol",
             "Unit_Test_Results","Ablation_Results","Compute_Cost","GO_STOP_Decision")
required_csv=("Data_Manifest","Training_Curves","Validation_Results","Free_Generation_Results",
              "Strong_Baseline_Comparison")

save(MAN/"environment.json",dict(host=platform.node(),python=sys.version,executable=sys.executable,
     libraries={p:importlib.metadata.version(p) for p in ("torch","numpy","scikit-learn","tokenizers","pymatgen")},
     frozen_alias="runtime.sh",precision="train BF16 autocast + native FP32; runtime FP32",
     selected_h20_runtime_receipts=sorted(p.name for p in MAN.glob("*_gpu*")),
     final_roster_read=False))

paths=set()
exp=ROOT.parent
for stem, rel in (
    ("P147_P153_", ("src/train_codec153.py","src/sample_codec153.py","src/codecs153.py","src/value_data153.py","SHA256SUMS")),
    ("P141_P145_", ("src/train141.py","src/eval141.py","src/condition141.py","src/target141.py","manifests/disjointness_proof.json","data/dataset_A_snapshot.jsonl.gz")),
    ("P116_", ("src/prep116.py","manifests/historical_coverage.csv","manifests/target_admission_ledger.csv",
               "manifests/experiment_lock.json","manifests/test_targets.json","data/test/generated.json","data/test/pools.json")),
    ("P30_", ("src/mask30.py",)),
    ("P111_", ("src/b2_prompt.py","src/select111.py","src/reconstruct111.py","src/metrics111.py","src/property111.py")),
    ("P108_", ("inference/scheduler_interface.py",)),
):
    p=next(exp.glob(stem+"*"))
    paths.update(p/r for r in rel)
paths.add(exp.parent/"p15_20261122/src/constraints.py")
for p in (DATA/"extended_codec").glob("*_learning.csv"):
    assert p.stat().st_size>0
for r in read(P[116]/"manifests/experiment_lock.json")["models"]:
    if r["training_seed"]==9301:
        assert sha(r["path"])==r["sha256"]
        paths.add(Path(r["path"]))
for p in (P153/"data/codec_training").glob("*/epoch_08.pt"):
    paths.add(p)
assert all(p.is_file() and "final_holdout_sealed" not in p.name for p in paths)
table(MAN/"Source_Identity.csv",[dict(path=str(p),size=p.stat().st_size,sha256=sha(p)) for p in sorted(paths)])

s=[x for x in SEC.values()]
for path in s:
    for key in required_md:
        assert (path/(key+".md")).is_file(), (path,key)
    for key in required_csv:
        assert (path/(key+".csv")).is_file(), (path,key)

for stage in ("late_branch","extended_codec"):
    d=DATA/stage
    g=read(d/"generated.json")
    end=read(d/"evaluation/work/endpoint_records.json")
    assert {r["record_id"] for r in g}=={r["row_id"] for r in end}
    for r in end:
        s=r["geometry"]
        if s.get("cif") and s.get("cif_sha256"):
            assert sha(s["cif"])==s["cif_sha256"]
    if stage=="late_branch":assert len(g)==512
    else:assert len(g)==1536

save(MAN/"delivery_validation.json",dict(stage_required_files=65+5,
     verified_new_raw_requests=2048,cohort155=read(MAN/"extend_done.json"),
     cohort157=read(MAN/"branch_done.json"),checks="Full request IDs and all recorded CIF SHA; source code identity; delivery names",status="PASS",final_roster_access=False))
