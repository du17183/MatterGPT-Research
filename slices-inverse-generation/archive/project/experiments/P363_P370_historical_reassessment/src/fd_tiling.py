"""Check deterministic memory-bounded perturbation slabs on the P350 dev points."""
import csv
import sys
from pathlib import Path
from time import perf_counter_ns

import numpy as np
from derivatives import GeometryDerivatives, exact_step_points
from study import panel

OUT = Path(__file__).resolve().parents[1]
LIMIT = 512 * 1024

def arrays_per_probe(c):
    # Historical counter for the estimated work array size per perturbation.
    return 8*(len(c.U)**2 + 9 + 6*len(c.U) + len(c.i) + len(c.pairs))

def same(a,b):
    return a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes()

def main():
    rows = []
    for record, solver, context in panel():
        candidate = GeometryDerivatives(context)
        lo,hi = np.asarray(solver["opts"]["bounds"]).T
        per = arrays_per_probe(context)
        limit = LIMIT // per
        if not limit:
            rows.append(dict(case=record["case_id"],phase="none",status="ONE_PROBE_EXCEEDS_CAP",per_probe=per))
            continue
        for phase in ("initial","solution"):
            value = np.clip(solver["x0"],lo,hi) if phase=="initial" else np.asarray(solver["output"]["x"])
            points,_ = exact_step_points(value,lo,hi)
            native = np.asarray([candidate.native(point) for point in points])
            for repeat in range(6):
                for arm in (("full","bounded") if repeat%2==0 else ("bounded","full")):
                    width = len(points) if arm=="full" else min(limit,len(points))
                    start = perf_counter_ns()
                    output = np.concatenate([candidate.batch(points[j:j+width],"ordered_c")
                                             for j in range(0,len(points),width)])
                    elapsed = perf_counter_ns()-start
                    rows.append(dict(case=record["case_id"],phase=phase,status="PASS" if same(native,output)
                                     else "STENCIL_DIFFERENCE",arm=arm,repeat=repeat,probes=len(points),
                                     max_width=width,max_estimated_work_bytes=width*per,per_probe=per,nanoseconds=elapsed))
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with (OUT/"P366_FD_Tiling_Development.csv").open("w",newline="") as f:
        w = csv.DictWriter(f,fieldnames=keys)
        w.writeheader()
        w.writerows(rows)

if __name__ == "__main__":
    main()
