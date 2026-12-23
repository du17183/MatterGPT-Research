"""Isolated Python/NumPy allocations, separate from scored worker timing."""
from resource import getrusage,RUSAGE_SELF
from p400_common import put
from objective_budget import steps,points,chunks
import time
import tracemalloc
import numpy as np
import json
from pathlib import Path

def measure_one(q,x,lo,hi,case,d,index):
    reference=None
    rows=[]
    indices=np.arange(len(x))
    shift=steps(x,lo,hi,1e-8)
    modes=["original","ordered","k1","k2","k4","k8","k16","k32","m512","m2048"]
    for mode in modes:
        limit=chunks(len(x),q.workspace_row(),mode,len(x))
        out=np.empty_like(x)
        # Acquire the result and hold primary working buffers at one real
        # point in the call graph, separately from the gradient timing.
        before=getrusage(RUSAGE_SELF).ru_maxrss
        q.cpp_state()
        tracemalloc.start()
        before_live=tracemalloc.get_traced_memory()[0]
        resident=None
        for j in range(0,len(x),limit):
            subset=indices[j:j+limit]
            pts=points(x,shift,subset)
            out[subset]=q.evaluate(pts,"original" if mode=="original" else "ordered")
            if j==0:
                resident=q.data(pts)
                snapshot=tracemalloc.take_snapshot()
                trace_numpy=[v.size for v in snapshot.traces if v.domain==np.lib.tracemalloc_domain]
                own=getrusage(RUSAGE_SELF).ru_maxrss
                del resident
        current,peak=tracemalloc.get_traced_memory()
        tracemalloc.stop()
        if reference is None:reference=out.copy()
        rows.append(dict(case=case,solver=index,mode=mode,width=limit,dimension=len(x),
            exact=out.tobytes()==reference.tobytes(),array_budget_model_B=q.workspace_row()*limit,
            combined_allocator_peak_B=peak-before_live,tracked_numpy_live_B=sum(trace_numpy),
            tracked_numpy_live_count=len(trace_numpy),rss_kib_before=before,rss_kib_during=own,
            rss_kib_after=getrusage(RUSAGE_SELF).ru_maxrss))
    put(d/f"memory_{index}.json",rows)
