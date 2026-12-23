"""Ordered commit, numerical sentinels, and partition-invariant sum probes."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from fractions import Fraction
from hashlib import sha256
from math import fsum
from threading import local
from time import perf_counter
import os

import numpy as np
from kernel import Kernel
from workbench import equal


def sparse_guard(q,x,pts,targets,raw,sentinels,cap):
    n=len(pts)
    if cap < n+1+len(sentinels)+n:
        return None,0,'RESERVATION_REJECT'
    out=raw.copy()
    ref=np.asarray([q.native(pts[i]) for i in sentinels])
    trigger=(not np.all(np.isfinite(out))) or (not equal(out[sentinels],ref))
    if trigger:
        # Base was already evaluated on the original path. Each completed
        # reference and fallback coordinate is charged, even if reused here.
        out=np.asarray([q.native(p) for p in pts])
    return out,n+1+len(ref)+n*int(trigger),'SCALAR_REPLAY' if trigger else 'FAST'


def terms_for_row(q,x):
    c=q.c
    _,_,_,gram,_,distance=q.physical(x)
    answer=[]
    for k,r in enumerate(gram):
        square=(np.float64(r)-np.float64(c.targ[k]))**2
        if c.diag[k]:
            s=c.bsig[np.count_nonzero(c.diag[:k])]
            answer.append(square+(4*c.kc)*(s/np.sqrt(max(r,1e-10)))**12)
        else:answer.append(c.weights[k]*square)
    for r,s,d in zip(distance,c.sig,c.cut):
        v=max(r,1e-8)
        if v<d:answer.append((4*c.ku)*(s/v)**12)
    return answer


def exact_sum(values,partitions=1):
    """Use units of minimum positive subnormal and round once to FP64."""
    buckets=[0]*partitions
    for i,v in enumerate(values):
        num,den=float(v).as_integer_ratio()
        buckets[i%partitions]+=num << (1074-(den.bit_length()-1))
    return float(Fraction(sum(buckets),1<<1074))


def left_sum(values):
    out=0.
    for x in values:out+=x
    return out


def socket_cores():
    allowed=os.sched_getaffinity(0)
    physical={}
    from pathlib import Path
    for n in sorted(allowed):
        path=Path(f'/sys/devices/system/cpu/cpu{n}/topology')
        if (path/'physical_package_id').is_file():
            sock=(path/'physical_package_id').read_text().strip()
            core=(path/'core_id').read_text().strip()
        else:sock,core='0',str(n)
        physical.setdefault((sock,core),n)
    return [n for (s,c),n in physical.items() if s==next(iter(physical))[0]]


def gather_perturbations(pool, contexts, blocks, mode, tls=None):
    """Evaluate blocks; only a full, correctly keyed result can be committed."""
    data=[np.empty(len(pt)) for _,pt in contexts]
    seen=[np.zeros(len(pt),dtype=bool) for _,pt in contexts]
    tls=local() if tls is None else tls

    def run(row):
        ci,ids=row
        if not hasattr(tls,'kernels'):tls.kernels={}
        if ci not in tls.kernels:
            tls.kernels[ci]=Kernel(contexts[ci][0].c)
        q=tls.kernels[ci]
        return ci,ids,q.evaluate(contexts[ci][1][ids],'original')

    futures=[pool.submit(run,row) for row in blocks]
    events=[]
    for take in (futures if mode=='ordered_wait' else as_completed(futures)):
        ci,ids,v=take.result()
        if seen[ci][ids].any() or not np.isfinite(v).all():raise FloatingPointError('invalid objective completion')
        seen[ci][ids]=True
        data[ci][ids]=v
        events.append((ci,ids,v))
    if not all(s.all() for s in seen):raise ValueError('incomplete physical evaluation commit')
    return data,events
