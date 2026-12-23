"""Authentic P96 objective states and bounded CPU comparisons."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from resource import getrusage, RUSAGE_SELF
from time import perf_counter, process_time
import gzip
import json

import numpy as np
from scipy.optimize import fmin_l_bfgs_b, _lbfgsb
from scipy.optimize._numdiff import _adjust_scheme_to_bounds

from study import Context
from kernel import Kernel
from objective_budget import points, steps
from registry import ROOT, write_csv

CAP = 1500
H = 1e-8


def dump(path, value):
    path.write_text(json.dumps(value,indent=2,allow_nan=False,default=lambda x:x.tolist())+'\n')


def hash_array(x):
    return sha256(np.asarray(x,dtype=np.float64).tobytes()).hexdigest()


def equal(a,b):
    return hash_array(a)==hash_array(b)


def relative(a,b):
    return float(np.linalg.norm(np.asarray(a)-b)/max(np.linalg.norm(b),1e-30))


def contexts():
    items=json.loads((ROOT/'manifests/micro_roster.json').read_text())
    for row in items:
        raw=(ROOT/row['path']).read_bytes()
        assert sha256(raw).hexdigest()==row['sha'], row['case']
        t=json.loads(gzip.decompress(raw))
        a=list(t['args'])
        for i in (2,5,6,15,20):
            a[i]=np.asarray(a[i],dtype=np.float64)
        data=Context(a,t['opts'])
        q=Kernel(data)
        lo,hi=np.asarray(t['opts']['bounds']).T
        states=[np.clip(t['x0'],lo,hi),np.asarray(t['iterates'][len(t['iterates'])//2]),np.asarray(t['output']['x'])]
        assert all(x.shape==lo.shape and np.all((x>=lo)&(x<=hi)) for x in states)
        yield row,t,q,lo,hi,states


def make_shift(x,h,lo,hi):
    hh=np.broadcast_to(h,x.shape).copy()
    hh,_=_adjust_scheme_to_bounds(x,hh,1,'1-sided',lo,hi)
    x1=x+hh
    assert np.all((x1>=lo)&(x1<=hi)) and np.all(x1!=x)
    return x1


class OutOfBudget(Exception):
    pass


class Objective:
    def __init__(self,q,method='original',cap=None):
        self.q,self.method,self.cap=q,method,cap
        self.used=0
        self.calls=0
        self.rejected=0
        self.wall=0.

    def base(self,x):
        return float(self.eval(x[None,:],scalar=True)[0])

    def eval(self,x,scalar=False):
        n=len(x)
        if self.cap is not None and self.used+n>self.cap:
            self.rejected+=1
            raise OutOfBudget
        self.used+=n
        self.calls+=1
        start=perf_counter()
        try:
            if scalar or self.method=='scalar':
                y=np.asarray([self.q.native(p) for p in x])
            else:
                y=self.q.evaluate(x,self.method)
            if not np.all(np.isfinite(y)):
                raise FloatingPointError('nonfinite P96 objective')
            return y
        finally:
            self.wall+=perf_counter()-start

    def at(self,x,x1,ids):
        return self.eval(points(x,x1,ids))


def b3(ev,x,lo,hi,**kw):
    ids=np.arange(len(x))
    x1=steps(x,lo,hi,H)
    y=ev.base(x)
    return y,(ev.at(x,x1,ids)-y)/(x1-x),{}


def reference(q,x,lo,hi):
    e=Objective(q)
    ids=np.arange(len(x))
    h=np.finfo(float).eps**(1/3)*np.maximum(1.,abs(x))
    f0=e.base(x)
    # Higher-order one-sided reference remains within the box at active bounds.
    p,q2=stencil_points(x,lo,hi,h)
    d1,d2=p-x,q2-x
    center=((e.at(x,p,ids)-f0)/d1*d2-(e.at(x,q2,ids)-f0)/d2*d1)/(d2-d1)
    branch=q.active_branch(x)
    affected=np.array([any(np.any(q.active_branch(pt)!=branch) for pt in (pi,qi))
                       for pi,qi in zip(points(x,p,ids),points(x,q2,ids))])
    analytic=q.analytic(x)
    return analytic,center,affected,e.used


def stencil_points(x,lo,hi,h):
    room_lo=x-lo
    room_hi=hi-x
    central=(room_lo>=h)&(room_hi>=h)
    forward=room_hi>=room_lo
    distance=np.where(forward,room_hi,room_lo)
    step=np.minimum(h,distance/2)
    signed=np.where(forward,step,-step)
    d1=np.where(central,h,signed)
    d2=np.where(central,-h,2*signed)
    p=np.clip(x+d1,lo,hi)
    q=np.clip(x+d2,lo,hi)
    assert np.all((p!=x)&(q!=x)&(p!=q))
    return p,q


def solve_start(q,x0,lo,hi,opts,gradient=b3,method='original',cap=CAP):
    """True Stage 2, without downstream reconstruction. Whole FG or stop."""
    ev=Objective(q,method,cap=cap)
    hashes=sha256()
    events,accepted=[],[]
    last=None
    call=0
    started=perf_counter()
    cpu=process_time()
    orig=_lbfgsb.setulb

    def step(*args):
        orig(*args)
        task=tuple(map(int,args[11]))
        hashes.update(repr((task,hash_array(args[1]),float(args[5]),hash_array(args[6]))).encode())

    def fg(x):
        nonlocal last,call
        before=ev.used
        clock=perf_counter()
        try:
            reserve=getattr(gradient,'reserve',lambda d:d+1)(len(x))
            if ev.used+reserve>cap:
                ev.rejected+=1
                raise OutOfBudget
            f,g,_=gradient(ev,x,lo,hi,call=call,previous=last)
        except OutOfBudget:
            events.append(dict(status='BUDGET_ATOMIC_STOP',used_partial_rows=ev.used-before))
            raise
        if not np.all(np.isfinite(g)):
            raise FloatingPointError('nonfinite full gradient')
        last=(x.copy(),f,g.copy())
        events.append(dict(status='FG_COMPLETE',x=x.copy(),f=f,g=g.copy(),physical=ev.used-before,
                           objective_s=ev.wall,wall=perf_counter()-clock))
        call+=1
        return f,g

    def accept(x):
        assert last is not None and np.array_equal(x,last[0])
        accepted.append(last)

    _lbfgsb.setulb=step
    try:
        kwargs={k:opts[k] for k in ('m','factr','pgtol','maxiter','maxls')}
        endpoint,f,info=fmin_l_bfgs_b(fg,x0,bounds=list(zip(lo,hi)),maxfun=10**9,callback=accept,**kwargs)
        g=info['grad'];task=info['task'];flag=int(info['warnflag'])
    except OutOfBudget:
        winner=accepted[-1] if accepted else last
        if winner is None:
            raise RuntimeError('No complete gradient was affordable')
        endpoint,f,g=winner
        task='PHYSICAL_BUDGET_ATOMIC_FG'
        flag=1
    finally:
        _lbfgsb.setulb=orig
    return dict(endpoint=endpoint,gradient=g,f_end=f,task=task,warnflag=flag,nit=len(accepted),
                physical=ev.used,physical_limit=cap,objective_invocations=ev.calls,budget_rejections=ev.rejected,
                stage2_seconds=perf_counter()-started,cpu_seconds=process_time()-cpu,objective_seconds=ev.wall,
                peak_rss_kib=getrusage(RUSAGE_SELF).ru_maxrss,trajectory_sha=hashes.hexdigest(),
                endpoint_sha=hash_array(endpoint),projected_g=float(np.linalg.norm(endpoint-np.clip(endpoint-g,lo,hi),np.inf)),
                native_pgtol=opts['pgtol'],events=events)


def prime(path):
    path.mkdir(parents=True,exist_ok=True)
    table=[]
    for row,t,q,lo,hi,states in contexts():
        for j,x in enumerate(states):
            a,b,switch,count=reference(q,x,lo,hi)
            ev=Objective(q)
            f,g,_=b3(ev,x,lo,hi)
            check=switch==0
            if not np.any(check):
                raise RuntimeError('No differentiable reference coordinate')
            name=f'{row["case"]}_{j}.npz'
            np.savez_compressed(path/name,x=x,lo=lo,hi=hi,analytic=a,central=b,stable=check,f=f,b3_grad=g)
            table.append(dict(case=row['case'],state=j,dimension=len(x),baseline_calls=ev.used,ref_calls=count,
                              reference_consistency=relative(a[check],b[check]),branch_changes=int(switch.sum()),
                              active_bounds=int(np.count_nonzero((x==lo)|(x==hi))),artifact=name,objective=float(f)))
    write_csv(path/'input_verification.csv',table)
    print('Declared inputs verified',len(table),flush=True)


if __name__=='__main__':
    prime(ROOT/'manifests/objective_states')
