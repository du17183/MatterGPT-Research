"""FP64 layout, batching, evaluated-row order and thread sensitivity on archived real objectives."""
from itertools import product
from time import perf_counter
import inspect
import os, random
from statistics import median

import numpy as np
from scipy.optimize._numdiff import approx_derivative
from threadpoolctl import threadpool_limits,threadpool_info
from derivatives import GeometryDerivatives, exact_step_points
from p400_common import OUT,table,put
from study import digest,panel

R=OUT/"P397_ordered_batch_fair_comparison"


def main():
    allowed=sorted(os.sched_getaffinity(0))
    assert len(allowed)>=2
    rows=[]
    xset=list(panel())[:3]
    assert len(xset)==3
    for n,(r,t,c) in enumerate(xset):
        b=np.asarray(c.opt["bounds"],dtype=np.float64)
        lo,hi=b.T
        x=np.clip(np.asarray(t["x0"],dtype=np.float64),lo,hi)
        view=GeometryDerivatives(c)
        z=view.native(x)
        pts,h=exact_step_points(x,lo,hi)
        grad0=np.asarray(approx_derivative(view.native,x,f0=z,method="2-point",abs_step=1e-8,bounds=(lo,hi)))
        setup=list(product((1,2),("C","F"),(False,True),(8,32,0)))
        random.Random(396+n).shuffle(setup)
        for threads,layout,reverse,target_width in setup:
            order=np.arange(len(pts))[::-1] if reverse else np.arange(len(pts))
            size=target_width or len(pts)
            physical=len(pts)+1
            result=[]
            view.tr.clear()
            with threadpool_limits(limits=threads,user_api="blas"):
                for rep in range(4):
                    vec=np.empty(len(pts))
                    ts=perf_counter()
                    f=view.native(x)
                    for i in range(0,len(pts),size):
                        j=order[i:i+size]
                        points=np.array(pts[j],order=layout)
                        vec[j]=view.batch(points,"ordered_c")
                    timing=perf_counter()-ts
                    result.append(timing)
                g=np.divide(vec-f,h,out=np.zeros_like(h),where=h!=0)
                actual=[v["num_threads"] for v in threadpool_info() if v["user_api"]=="blas"]
            rows.append(dict(case=n,layout=layout,requested_threads=threads,actual_threads=actual,
                reverse=reverse,coordinates=len(pts),batch_width=size,batches=(len(pts)+size-1)//size,physical=physical,
                time_s=median(result[1:]),bitwise=digest(g)==digest(grad0),max_abs=float(np.abs(g-grad0).max()),
                estimated_peak_bytes=view.tr["working_array_estimated_bytes"],rng_seed=396+n))
            view.tr.clear()
    table(R/"P397_Local_Layout_Threads.csv",rows)
    put(R/"P397_Local_Metadata.json",dict(scipy_approx_has_workers="workers" in inspect.signature(approx_derivative).parameters,
        cores=allowed, source="P352 archived true objective contexts, developmental microbenchmark"))
    print("local ablation",len(rows),"bitwise",sum(x["bitwise"] for x in rows))


if __name__=="__main__":
    main()
