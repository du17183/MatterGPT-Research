"""Validate final artifacts and recheck the published invariant counts."""
import ast
import csv
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text())

need=("Source_Code_Audit.md","Data_Pipeline_Audit.md","Multi_Edge_Statistics.csv","Translation_Distribution.csv",
      "Multi_Edge_Analysis.md","Representation_Comparison.md","Information_Loss_Report.md","Toy_Graph_Tests.md",
      "Toy_Graph_Results.json","Geometry_Error_Association.md","Literature_Audit.md","Optional_I02B_Protocol.md",
      "GO_STOP_Decision.md","Examples.jsonl")
assert all((ROOT/("P123_"+p)).stat().st_size>0 for p in need)
for p in (ROOT/"src").glob("*.py"):ast.parse(p.read_text())
raw=Counter()
with gzip.open(ROOT/"data/all_raw_and_canonical_edges.jsonl.gz","rt") as f:
    for line in f:
        r=json.loads(line)
        raw[r["scope"]]+=1
        assert hashlib.sha256(r["raw"].encode()).hexdigest()==r["raw_sha"]
assert raw=={"P120":25225,"I01_requests":500}
with (ROOT/"P123_Multi_Edge_Statistics.csv").open() as f:
    rows={(r["scope"],r["basis"],r["split"]):r
        for r in csv.DictReader(f) if r["stratum"]=="overall"}
assert int(rows["P120","E2_representatives","all"]["graphs_with_multi"])==20032
assert int(rows["I01_certified","E2_representatives","test"]["graphs_with_multi"])==83
p=np.load(ROOT/"data/B4_edges_cpu.npz",allow_pickle=False)
assert len(p["id"])==495 and len(p["edge_attr"])==39756
assert np.array_equal(p["edge_attr"][p["reverse_index"]],-p["edge_attr"])
assert read("data/engineering.json")["p6_chart_check"]["max_with_switch"]<1e-8
assert read("data/pyg_batch.json")["match_roundtrip"]
tests=read("P123_Toy_Graph_Results.json")
assert len(tests)==5 and tests[-1]["I01_inputs_bitwise_equal"] and tests[-1]["max_length_gap_A"]>1
z=read("data/geometry_summary.json")
assert z["failure_count"]==0 and z["rank"]["test"]["n"]==105
assert z["rank"]["test"]["stage1"]["B3_mean_equation"]["B4_strictly_more_rank"]==57
g=read("data/GFN_archived_diagnostic.json")
assert g["split"]["all"]["n"]==g["n_raw"]==48 and g["split"]["all"]["B4_beats_native_init"]==13
assert all(read(k)["gpu_h"]==0 for k in ("data/census.json","data/engineering.json","data/pyg_batch.json","data/geometry_summary.json","data/GFN_archived_diagnostic.json"))
print("P123 report, archive identities, CPU batch, measured counters and saved analysis verified")
