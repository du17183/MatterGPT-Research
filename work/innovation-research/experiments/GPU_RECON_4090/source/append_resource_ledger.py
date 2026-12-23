"""Append stage-specific instrumented spans to pipeline resource ledgers."""
from collections import defaultdict
import csv
from pathlib import Path
import sys

e=Path(sys.argv[1])
def read(path):
    return list(csv.DictReader(path.open())) if path.is_file() else []
def write(path,rows):
    with path.open("w") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        writer.writeheader()
        writer.writerows(rows)

gpu_file=e/"GPU_Resource_Ledger.csv"
cpu_file=e/"CPU_Resource_Ledger.csv"
gp=[r for r in read(gpu_file) if r["arm"] in ("g01-staged","staged","best-barrier","overlap","bounded")]
cp=[r for r in read(cpu_file) if r["arm"] in ("g01-staged","staged","best-barrier","overlap","bounded")]
means=defaultdict(float)
counts=defaultdict(int)
for path in (e/"stage1_refinement_analysis/control/relax_runs.csv",
             e/"stage2_gpu_potential/sl-exact/relax_runs.csv"):
    for r in read(path):
        key=(path.parent.name,r["device"])
        means[key]+=float(r["wall_s"])
        counts[key]+=1
for (name,device),seconds in means.items():
    row=dict(arm=f"relax_{name}_{device}",wall_s=seconds,observations=counts[name,device],
             timing_scope="sum of measured around individual relaxation calls with share of host time")
    (gp if device=="cuda" else cp).append(row)
for row in read(e/"stage3_batch_refinement/native-graph-parity/optimizer_runs.csv"):
    out=dict(arm="G04_G05_"+row["mode"],wall_s=row["wall_s"],observations=row["requests"],
             torch_peak_allocated_bytes=row.get("peak_bytes"),
             timing_scope="optimizer arm wall including packing, synchronization and fallback")
    (cp if row["mode"].startswith("cpu") else gp).append(out)
for row in read(e/"stage4_gpu_solver/full/solver_timings.csv"):
    out=dict(arm="Stage2_"+row["method"],wall_s=row["host_wall_s"],observations=row["batch"],
             repeat_or_statistic=row["run"],timing_scope="Stage 2 solve wall per timing record, not a GPU quota bill",
             numerical_device_span_s=row.get("device_span_s"))
    (cp if row["method"].startswith("cpu") else gp).append(out)
for row in read(e/"stage6_heterogeneous_pipeline/gpu_coexist.csv"):
    gp.append(dict(arm="G09_"+row["mode"],wall_s=row["process_wall_s"],observations=row["generate_calls"],
                   torch_peak_allocated_bytes=row["torch_peak_bytes"],repeat_or_statistic=row["repeat"],
                   timing_scope="resident model competition microbenchmark with matched calls"))
write(gpu_file,gp)
write(cpu_file,cp)
