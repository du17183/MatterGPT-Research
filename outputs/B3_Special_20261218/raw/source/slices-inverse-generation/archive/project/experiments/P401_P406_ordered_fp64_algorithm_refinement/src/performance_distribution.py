"""Summarize measured time distributions without treating gradients as samples."""
import numpy as np
from p400_common import OUT,csvrows,table

for phase,name in ((404,"Runtime_Comparison"),(405,"Runtime_Results")):
    d=next(OUT.glob(f"P{phase}_*"))
    rows=csvrows(d/f"P{phase}_{name}.csv")
    out=[]
    for arm in sorted({r["arm"] for r in rows}):
        group=[r for r in rows if r["arm"]==arm]
        for key in ("end_s","stage2_s","median_fg_s","largest_batch_s","cpu_s","process_peak_rss_kib","workspace_bound_bytes"):
            data=np.array([float(r[key]) for r in group if r.get(key) not in (None,"")])
            if not data.size:continue
            out.append(dict(arm=arm,metric=key,n=len(data),mean=float(data.mean()),p50=float(np.quantile(data,.5)),
                p95=float(np.quantile(data,.95)),maximum=float(data.max())))
    table(d/f"P{phase}_Performance_Distribution.csv",out)
