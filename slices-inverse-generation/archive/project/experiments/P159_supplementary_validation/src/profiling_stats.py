"""Summarize the H20 isolated traces and sampled utilization with their own clocks."""
from collections import Counter, defaultdict
from pathlib import Path
import csv
import json
import re
from statistics import mean, median

from core159 import ROOT, table

out=ROOT/"S4_h20_inference"
kernel_rows=[]
range_rows=[]
def union_us(intervals):
    end=0.0
    run=0.0
    for lo,hi in sorted(intervals):
        run+=max(hi-max(end,lo),0.)
        end=max(end,hi)
    return run

for trace in sorted(out.glob("*_inference_trace.json")):
    arm=trace.name.split("_")[0]
    events=json.loads(trace.read_text())["traceEvents"]
    gpu=[r for r in events if r.get("ph")=="X" and r.get("cat") in ("kernel","gpu_memcpy","gpu_memset") and r.get("dur",0)>0]
    assert gpu, trace
    ranges=[r for r in events if r.get("ph")=="X" and r.get("cat")=="user_annotation"]
    by_group=defaultdict(list)
    for r in gpu:
        by_group[r["cat"]].append(r)
    active=union_us([(g["ts"],g["ts"]+g["dur"]) for g in gpu])
    span=max(r["ts"]+r["dur"] for r in gpu)-min(r["ts"] for r in gpu)
    names=Counter()
    for r in gpu:
        names[r["name"]] += float(r["dur"])*1e-6
    for rank,(name,t) in enumerate(names.most_common(12),1):
        range_rows.append(dict(arm=arm,kind="GPU top kernel or copy by service seconds",rank=rank,name=name,seconds=t))
    for name in sorted({r["name"] for r in ranges}):
        g=[r for r in ranges if r["name"]==name]
        range_rows.append(dict(arm=arm,kind="host user-annotation range",name=name,count=len(g),
                               seconds=sum(r.get("dur",0) for r in g)*1e-6))
    kernel_rows.append(dict(arm=arm,trace=str(trace),kernel_count=len(by_group["kernel"]),copy_count=len(by_group["gpu_memcpy"]),
        active_union_seconds=active*1e-6,first_to_last_gpu_event_seconds=span*1e-6,
        active_fraction=active/span,uncovered_gpu_span_seconds=(span-active)*1e-6))
table(out/"GPU_Profiler_Activity.csv",kernel_rows or [dict(status="NOT_EVALUATED")])
table(out/"GPU_Profiler_Ranges.csv",range_rows or [dict(status="NOT_EVALUATED")])
nv=[]
for file in sorted((ROOT/"logs").glob("nvml_*.csv")):
    with file.open(newline="") as f:
        load=[int(x[1].strip().removesuffix("%")) for x in csv.reader(f) if len(x)>4 and re.fullmatch(r"\s*\d+\s*%\s*",x[1])]
    if load:
        nv.append(dict(stage=file.stem,samples=len(load),sample_period_ms=500,gpu_util_median_pct=median(load),gpu_util_mean_pct=mean(load),
                       gpu_util_max_pct=max(load),observations_zero_pct=sum(x==0 for x in load),source=str(file)))
table(out/"NVML_Utilization_Samples.csv",nv or [dict(status="NOT_EVALUATED")])
