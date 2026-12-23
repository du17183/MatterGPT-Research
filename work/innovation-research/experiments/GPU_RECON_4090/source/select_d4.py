"""Use the frozen metrics and selection functions for every admissible pool."""
import argparse
import importlib.util
import os
from pathlib import Path
import sys
from time import perf_counter

parser = argparse.ArgumentParser()
for name in ("frozen_script", "upstream", "output"):
    parser.add_argument(name, type=Path)
parser.add_argument("--select", type=int, required=True)
args = parser.parse_args()
started = perf_counter()
spec = importlib.util.spec_from_file_location("pool_frozen", args.frozen_script)
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
assert os.environ["CUDA_VISIBLE_DEVICES"] == ""
base.add_sources(111, 38, 65, 28)
sys.path[:0] = [str(x) for x in (
    base.EXPERIMENTS / "P30_constrained_curriculum/src",
    base.REPO / "archive/project/p15_20261122/src", args.upstream / "src",
    args.upstream / "MatterGPT/1_train_generate",
)]
import metrics111
from select111 import take

metrics111.D = args.output.parent
metrics111.prepare(args.output.name)
results = []
for pool in base.read(args.output / "pools.json"):
    rows = pool["rows"]
    available = [row for row in rows if row["valid"]]
    assert all(row["P0"] is not None and row["eform"] is not None and row["gap"] is not None
               and row["fingerprint"] for row in available)
    indices, decisions = take(rows, pool["distance"], "D4", min(len(rows), args.select),
                              pool["seed"], pool["target_id"])
    chosen = [rows[i] for i in indices]
    valid = [x for x in chosen if x["valid"]]
    results.append(dict(target=pool["target_id"], candidates=len(rows), reasonable_cifs=len(available),
                        unique_reasonable=pool["pool_e3"], delivered=perf_counter(),
                        selected_ids=[x["id"] for x in chosen], selected_valid=len(valid),
                        selected_unique=len({x["e3"] for x in valid}),
                        decisions=decisions))
base.write(args.output / "pipeline_result.json", dict(start=started, end=perf_counter(), pools=results))
