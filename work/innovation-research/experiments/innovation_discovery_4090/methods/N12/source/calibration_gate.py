"""Finite-sample feasibility of bounded-loss conformal risk control."""
import csv
import json
import sys
from pathlib import Path

exp=Path(sys.argv[1])
data=list(csv.DictReader((exp/"Data_Split_Overlap_Audit.csv").open()))
declared={r["composition"] for r in data if r["role"]=="calibration"}
baseline=json.loads((exp/"baselines/pipeline/pipeline_result.json").read_text())
ids={r["structure_group"]:r["composition"] for r in data}
completed={ids[baseline["target"]]}
overlap=declared&completed
n=len(overlap)
alpha=.10
receipt=dict(alpha=alpha,calibration_compositions=len(declared),complete_labeled_candidate_pools=n,
             measured_development_pools=len(completed),optimistic_risk_floor=1/(n+1),
             minimum_even_at_zero_observed_loss=9,action="FULL_RECONSTRUCTION",quality_control="NO_FORMAL_CALIBRATION")
out=exp/"pilot/n12"
out.mkdir(exist_ok=True)
(out/"calibration_gate.json").write_text(json.dumps(receipt,indent=2)+"\n")
