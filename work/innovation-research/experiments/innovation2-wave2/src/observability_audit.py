"""Measure resident RSS traces and the frozen audit's measured cost."""
from collections import defaultdict
import csv
import json
from pathlib import Path
import statistics
import sys

def read(p):
    return json.loads(p.read_bytes())

def main(root):
    d=root/"raw/055-060-observed"
    d.mkdir(exist_ok=True)
    sources=set(root.glob("raw/101-live-*-stream-d4-warm"))
    rows=[]
    audits=[]
    for path in sorted(sources):
        if not (path/"runtime.json").is_file():
            continue
        for p in sorted(path.glob("pool_*")):
            ev=read(p/"evaluation_runtime.json")["d4"]
            rows.append(dict(run=path.name,pool=p.name,stage="d4",sequence=ev["worker_sequence"],
                             process_peak_RSS_KiB=ev["worker_max_rss_kib"],pid=ev["worker_pid"]))
            for f in p.glob("draw-*.runtime.json"):
                launch=read(f)
                receipt=f.parent/f.name.removesuffix(".runtime.json")/"receipt.json"
                if not receipt.is_file():
                    continue
                r=read(receipt)
                if "worker_sequence" in launch:
                    rows.append(dict(run=path.name,pool=p.name,stage="p96",sequence=launch["worker_sequence"],
                                     process_peak_RSS_KiB=launch["worker_max_rss_kib"],pid=launch["worker_pid"]))
                audits.append(dict(run=path.name,pool=p.name,case=r["case"],
                                   reconstruction_wall_s=r["full_wall_s"],
                                   parity_probe_s=sum(x["parity_probe_wall_s"] for x in r["stages"])))
    for name,result in (("055_resident_max_RSS.csv",rows),("060_per_job_audit_times.csv",audits)):
        with (d/name).open("w") as f:
            w=csv.DictWriter(f,fieldnames=list(result[0]),lineterminator="\n")
            w.writeheader()
            w.writerows(result)
    by=defaultdict(list)
    for row in rows:
        by[row["stage"]].append(row["process_peak_RSS_KiB"]*1024)
    (d/"scope.json").write_text(json.dumps(dict(peak_rss_MiB={k:max(v)/2**20 for k,v in by.items()},
        parity_probe_median_s=statistics.median(x["parity_probe_s"] for x in audits),
        p96_combined_internal_median_s=statistics.median(x["reconstruction_wall_s"] for x in audits),
        scope="measured process peak RSS and repeated first-order checks from passing whole runs; no actual recycle policy or skipped audit evaluated."),
        indent=2)+"\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
