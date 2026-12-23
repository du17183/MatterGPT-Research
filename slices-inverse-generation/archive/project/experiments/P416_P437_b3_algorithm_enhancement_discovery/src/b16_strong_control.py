"""Compare B16 constant hoisting with plain broadcasting on the same 12 states."""
from resource import getrusage,RUSAGE_SELF
from statistics import median
from time import perf_counter
import os

import numpy as np
from registry import ROOT,write_csv
from system_pilots import inputs
from ordered_kernels import OrderedMetric
from systems import socket_cores
from workbench import equal


def main():
    pool=socket_cores();os.sched_setaffinity(0,{pool[min(4,len(pool)-1)]})
    all_rows=[]
    for meta,t,q,x,pts,dx in inputs():
        reference=q.evaluate(pts,'original');base=q.native(x)
        arms={'original':q,**{a:OrderedMetric(q.c,a) for a in ('broadcast','numpy','gather')}}
        for implementation in arms.values():implementation.evaluate(pts,'original')
        values={a:[] for a in arms}
        for repetition in range(20):
            order=list(arms)
            order=order[repetition%4:]+order[:repetition%4]
            for arm in order:
                start=perf_counter();y=arms[arm].evaluate(pts,'original');elapsed=perf_counter()-start
                assert equal(y,reference) and equal((y-base)/dx,(reference-base)/dx),(meta,arm)
                values[arm].append(elapsed)
        for arm,time in values.items():
            all_rows.append(dict(**meta,arm=arm,physical_calls_per_rep=len(pts),physical_calls_measured=20*len(pts),
                            warmup_calls=len(pts),repetitions=20,median_s=median(time),min_s=min(time),max_s=max(time),
                            gradient_exact=True,peak_rss_kib=getrusage(RUSAGE_SELF).ru_maxrss,affinity=next(iter(os.sched_getaffinity(0)))))
    dest=ROOT/'P432_B16_objective_dag_fusion'
    write_csv(dest/'P432_B16_Strong_Broadcast_Control.csv',all_rows)
    med={a:median(r['median_s'] for r in all_rows if r['arm']==a) for a in ('original','broadcast','numpy','gather')}
    text=(f'# B16 补充强基线\n\n12 个冻结真实状态在同一物理核上 20 轮交错热测。'
          f'四组目标和梯度全部逐位相同。B16 相对原 B3 的中位局部降时为 {1-med["numpy"]/med["original"]:.2%}；'
          f'相对常规 NumPy 批广播，常量跨批复用的独立局部降时为 {1-med["numpy"]/med["broadcast"]:.2%}。'
          '此补查用于归因，整程开发配对和独立放行规则保持封存。\n')
    (dest/'P432_B16_Strong_Broadcast_Control.md').write_text(text)
    print(text,flush=True)


if __name__=='__main__':main()
