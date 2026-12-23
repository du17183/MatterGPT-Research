"""Uniform paired repeated-timing and correctness receipts."""
from collections import defaultdict
from pathlib import Path
from random import Random
from statistics import mean,median
from time import perf_counter_ns,process_time_ns
from resource import getrusage,RUSAGE_SELF
import json
import numpy as np
from audit_stage import R,A,B,csv_write,quantile

def append(target,cid,k,arm,w,c,repeat,loops,correct,error):
    target.append(dict(case_id=cid,stratum=k,direction=arm[0],arm=arm[1],repeat=repeat,
                  wall_ns=w/loops,cpu_ns=c/loops,loops=loops,
                  correctness=correct,numeric_error=error,peak_worker_kib=getrusage(RUSAGE_SELF).ru_maxrss))
def compare_values(left,right,atol=1e-10):
    try:
        a=np.asarray(left,dtype=float);b=np.asarray(right,dtype=float)
        if a.shape!=b.shape:return False,None
        if not (np.isfinite(a).all() and np.isfinite(b).all()):return False,None
        fabs=float(np.max(abs(a-b),initial=0.))
        return fabs<=atol,fabs
    except (ValueError,TypeError):
        return left==right,None

def run(dest,identifier,case,methods,correct=compare_values,loops=8,repeats=7):
    functions=list(methods)
    ref=methods[functions[0]]()
    checks={}
    for key,fn in methods.items():
        checks[key]=correct(ref,fn())
    gen=Random("314337-"+case["case_id"]+"-"+identifier)
    for rep in range(repeats):
        gen.shuffle(functions)
        for key in functions:
            ti=perf_counter_ns();c=process_time_ns()
            for _ in range(loops):methods[key]()
            proc=process_time_ns()-c;cost=perf_counter_ns()-ti
            passed,err=checks[key]
            append(dest,case["case_id"],case["stratum"],(identifier,key),cost,proc,rep,loops,passed,err)
    return checks

def summarize(rows):
    d=defaultdict(list)
    for r in rows:d[r["arm"]].append(float(r["wall_ns"]))
    return [dict(arm=a,n=len(xs),p50_ns=median(xs),p95_ns=quantile(xs,.95),mean_ns=mean(xs))
            for a,xs in d.items()]

def confidence(values,seed=314337):
    g=Random(seed)
    boot=sorted(mean(g.choices(values,k=len(values))) for _ in range(20000))
    return mean(values),quantile(boot,.025),quantile(boot,.975)
