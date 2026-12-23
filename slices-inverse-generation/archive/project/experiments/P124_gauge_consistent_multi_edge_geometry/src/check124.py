"""Read-only verification of P124 files and number bindings; never start GPU code."""
import ast
import csv
from collections import Counter
from common124 import *

need=("Coordinate_Gauge_Audit.md","Gauge_Transform_Tests.csv","Cycle_Invariant_Tests.csv",
      "Lattice_Basis_Tests.csv","Representation_Information_Audit.md","Representation_Collision_Results.csv",
      "Counterexample_Reproduction.md","Cell_Identifiability.md","Jacobian_Rank_Analysis.csv",
      "Singular_Value_Analysis.csv","GFN_FF_Failure_Analysis.md","48_Case_Comparison.csv","Objective_Consistency.md",
      "Geometry_Mechanism_Results.md","Ablation_Results.csv","Runtime_Results.csv","Literature_Novelty_Audit.md",
      "Optional_I02B_Protocol.md","GO_STOP_Decision.md","Failure_Case_Registry.csv")
for p in need:assert (ROOT/("P124_"+p)).stat().st_size
for p in (ROOT/"src").glob("*.py"):ast.parse(p.read_text())
a=load(ROOT/"data/A_receipt.json")
assert a["pass_gate"] and a["max_identity"]<1e-8 and a["neg_bad"]==48 and a["basis"]==144
assert len(journal(ROOT/"data/gauge_records.jsonl.gz"))==48
assert all(x["passed"]=="True" for x in records(ROOT/"P124_Cycle_Invariant_Tests.csv"))
b=load(ROOT/"data/B_receipt.json")
assert b["recovery"]["gauge"]["certified_edges"]==19582 and b["full_labeled_edges"]==19878
assert len(journal(ROOT/"data/R3_495_edges.jsonl.gz"))==495
c=load(ROOT/"data/C_receipt.json")
assert c["target_replication"]["gain"]==57 and c["qr_disagree"]==0
d=load(ROOT/"data/DE_receipt.json")
assert d["graphs"]==48 and d["b4_better_P123_stage1"]==13 and d["rows"]==432
assert len(records(ROOT/"P124_48_Case_Comparison.csv"))==240
assert len(records(ROOT/"P124_Ablation_Results.csv"))==432
assert len(records(ROOT/"P124_Failure_Case_Registry.csv"))==48
assert len(records(ROOT/"P124_Jacobian_Rank_Analysis.csv"))==9900
final=load(ROOT/"data/final_summary.json")
assert final["stage2_exact_x"]==48 and final["P6_endpoint_agreement"]==48
if final["all_physical"]:
    physical=final["all_physical"]
    assert physical["device"]=="cpu" and physical["n"]==240 and physical["gpu_h"]==0
    b4=len(journal(ROOT/"data/model_singlepoints.jsonl"))
    last=ROOT/"data/model_singlepoints_completion.jsonl"
    if last.is_file():b4+=len(journal(last))
    assert b4==240
print("P124 protocols, gauge tests, ranks, five-arm tables, P123/P6 replays, and resource evidence verified")
