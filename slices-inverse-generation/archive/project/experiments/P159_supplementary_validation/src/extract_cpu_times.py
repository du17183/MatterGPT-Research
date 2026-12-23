"""Find actual P96 stage timings without repeating a historical evaluation."""
from core159 import DATA, ROOT, read, table
from pathlib import Path
import json
import re

all_jobs=[]
q=ROOT/"S5_end_to_end_pipeline"
for receipt in sorted(DATA.glob("e2e*/system_cold_receipt.json")):
    w=receipt.parent/"evaluation/work"
    summary=read(receipt)
    v=read(w/"endpoint_records.json")
    seen=set()
    for x in v:
        geo=x["geometry"]
        if "source_path" not in geo:
            continue
        path=Path(geo["source_path"])
        if path in seen:
            continue
        seen.add(path)
        result=read(path)
        report=read(path.parent/"deadline.json") if (path.parent/"deadline.json").exists() else {}
        timing=result.get("elapsed_seconds",result.get("wall_s",report.get("wall_s")))
        diag=result.get("diagnostics") or {}
        all_jobs.append(dict(arm=summary["arm"],block=summary["block"],row_id=x["row_id"],target=x["target_id"],
           status=geo["status"],seconds=timing,raw_fields=json.dumps(list(result)),
           stage_timings=json.dumps(diag.get("phases",diag.get("phase_seconds",{}))),source=str(path)))
table(q/"P96_Worker_Job_Receipts.csv",all_jobs or [dict(status="NOT_EVALUATED")])

resource=[]
for log in sorted((ROOT/"logs").glob("*.resources.txt")):
    name=log.name.removesuffix(".resources.txt")
    match=re.fullmatch(r"(assemble|reconstruct|p0|alignn|metrics)_(screen.*|dev.*|e2e.*)",name)
    if not match:
        continue
    content=log.read_text()
    def item(label):
        return next((line.removeprefix(label) for line in content.splitlines() if line.startswith(label)),None)
    resource.append(dict(stage=match.group(2),phase=match.group(1),
        cpu_user_s=item("\tUser time (seconds): "),cpu_system_s=item("\tSystem time (seconds): "),
        max_rss_kib=item("\tMaximum resident set size (kbytes): "),
        elapsed=item("\tElapsed (wall clock) time (h:mm:ss or m:ss): "),
        exit=item("\tExit status: "),source=str(log)))
table(q/"CPU_Resource_Times.csv",resource or [dict(status="NOT_EVALUATED")])
