"""Actual per-job P96 service time and failure costs; no new reconstruction."""
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr
from core159 import ROOT,DATA,read,table,save

raw=[]
out=[]
d=ROOT/"P159F_end_to_end_performance"
for arm in ("B1","B3"):
    p=DATA/f"quality_cpu_{arm}"/"evaluation/work"
    endpoint=read(p/"endpoint_records.json")
    group=defaultdict(list)
    found=set()
    cpu=set()
    jobs={}
    guard=read(p/"geometry_receipt.json")
    for case in endpoint:
        g=case["geometry"]
        if g.get("key") is None:continue
        src=p/"p96/work"/g["key"]/"guarded_result.json"
        if not src.is_file():continue
        if g["key"] in found:continue
        found.add(g["key"])
        obj=read(src)
        val=obj.get("wall_s")
        if val is None:continue
        r=dict(arm=arm,target=case["target_id"],job_id=g["key"],status=g["status"],
               c2_completed=case["terminal"] in ("EOS_FINISHED","NATURAL_EOS"),valid_geometry=bool(g["valid"]),
               raw_length=case["logical_tokens"],nodes=len(case["atom_symbols"]),service_wall_s=float(val))
        raw.append(r)
        cpu.add(g["key"])
        group["ALL_JOBS_WITH_TIMING"].append(r)
        group["VALID" if g["valid"] else "FAILED_WITH_SERVICE_TIME"].append(r)
    for k,items in group.items():
        q=[t["service_wall_s"] for t in items]
        out.append(dict(arm=arm,stratum=k,jobs=len(q),total_P96_requests=guard["input"],
                        attempted_jobs=guard["unique_jobs"],timed_distinct_jobs=len(cpu),
                        workers=guard["workers"],recon_pipeline_wall_s=guard["seconds"],service_wall_sum_s=sum(q),
                        mean_s=np.mean(q),p50_s=np.quantile(q,.5),p95_s=np.quantile(q,.95),p99_s=np.quantile(q,.99),
                        spearman_raw_length_vs_service=float(spearmanr(q,[t["raw_length"] for t in items]).statistic),
                        spearman_nodes_vs_service=float(spearmanr(q,[t["nodes"] for t in items]).statistic)))
table(d/"P159F_P96_Per_Job_Timing.csv",raw)
table(d/"P159F_P96_Time_By_Failure.csv",out)
print(out,flush=True)
