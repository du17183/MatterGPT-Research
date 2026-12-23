"""Verify count, model receipts and mandatory reports, without invoking a model."""
from pathlib import Path
from collections import Counter
import csv
import json
import re

root=Path(__file__).resolve().parents[1]
read=lambda path:json.loads(path.read_text())
protocol=(root/"manifests/user_protocol.md").read_text()
core=re.findall(r"^\d+\. (P159S_.+\.(?:md|csv))$",protocol,re.MULTILINE)
assert len(core)==19 and all((root/p).is_file() and (root/p).stat().st_size for p in core)
for index in range(8):
    path=next(root.glob(f"S{index}_*"))
    for p in ("Historical_Audit.md", "Experiment_Protocol.md", "Model_Identity.csv", "Training_Configuration.json",
              "Data_Manifest.csv", "Training_Curves.csv", "Timing_Raw.csv", "Generation_Results.csv", "Quality_Comparison.csv",
              "Ablation_Results.md", "Compute_Cost.md", "GO_STOP_Decision.md"):
        assert (path/p).is_file(), path/p
r=root/"manifests"
status=read(r/"final_status.json")
receipts=[read(p) for p in r.glob("*_receipt_gpu.json")]
assert len(receipts)==len(list(r.glob("*_lease.json")))
assert sum(x["wall_s"] for x in receipts)==status["gpu_hours"]*3600 or abs(sum(x["wall_s"] for x in receipts)-status["gpu_hours"]*3600)<1e-7
assert status["gpu_hours"]<=16.0 and not status["p160_allowed"] and not status["heldout_final_opened"]
h=read(r/"historical_audit.json")
assert h["status"]=="PASS" and not h["final_access"] and h["frozen_items"]==52272
for folder in sorted((root/"data").glob("screen*")):
    outputs=list(folder.glob("*_outputs.json"))
    if not outputs:
        continue
    assert len(outputs)==1
    rec=read(outputs[0].with_name(outputs[0].name.replace("_outputs","_receipt")))
    data=read(outputs[0])
    assert int(rec["requests"])==len(data)==len({z["request_id"] for z in data})
    assert {z["checkpoint_sha256"] for z in data}=={rec["weight"]}
    assert all(len(z["tape_sha256"])==64 and len(z["token_ids"])==z["logical_tokens"] for z in data)
    if (folder/"per_target_metrics.csv").is_file():
        with (folder/"per_target_metrics.csv").open(newline="") as handle:
            totals=Counter(x["selection"] for x in csv.DictReader(handle))
        assert totals=={"RAW":len(data)//8,"D2":len(data)//8,"D4":len(data)//8}
print("PASS: 19 root deliverables, all 8 stage reports, leases, fixed denominators and screen validity")
