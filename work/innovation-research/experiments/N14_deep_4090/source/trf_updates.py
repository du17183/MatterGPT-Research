"""Shared Gram-slot residual kernel under SciPy's bounded trust-region solver."""
from time import perf_counter
import numpy as np
from scipy.optimize import least_squares


def solve_trf_updates(problem,x,lo,hi,selective):
    cached_x=cached_frame=None
    previous=None
    age=0
    toggles=0
    trace=[]
    jac_ref=0
    def frame(q):
        nonlocal cached_x,cached_frame
        if cached_x is None or not np.array_equal(q,cached_x):
            cached_x=q.copy()
            cached_frame=problem.frame(q)
        return cached_frame
    def f(q):
        return frame(q).value
    def j(q):
        nonlocal previous,age,toggles,jac_ref
        current=frame(q)
        branch=np.empty(0,dtype=int)
        action="full"
        if selective and previous is not None:
            q0,c0,j0=previous
            step=q-q0
            delta=current.value-c0.value
            err=delta-j0@step
            eta=float(np.linalg.norm(err)/max(1e-12,np.linalg.norm(delta)))
            branch=np.flatnonzero(c0.signature!=current.signature)
            toggles+=int(branch.size>0)
            norm=float(step@step)
            if age<4 and norm>1e-24 and eta<.28:
                begin=perf_counter()
                new=j0+np.outer(err,step)/norm
                problem.charge("secant",begin)
                if branch.size:
                    new[branch]=problem.exact(q,current,rows=branch)
                age+=1
                action="partial" if branch.size else "reuse"
            else:
                new=problem.exact(q,current)
                jac_ref+=1
                age=0
        else:
            new=problem.exact(q,current)
            jac_ref+=1
        previous=(q.copy(),current,new)
        trace.append(dict(action=action,branch_rows=branch.tolist(),jac_age=age))
        return new
    r=least_squares(f,x,jac=j,bounds=(lo,hi),method="trf",ftol=1e-9,xtol=1e-9,gtol=5e-6,max_nfev=120)
    # Perform true Jacobian stop check for the selective arm so a stale
    # approximation cannot define the physical stopping criterion.
    terminal=frame(r.x)
    gradient=(problem.exact(r.x,terminal).T@terminal.value)*(hi-lo)
    free=~(((r.x<=lo+1e-10)&(gradient>0))|((r.x>=hi-1e-10)&(gradient<0)))
    actual_kkt=float(np.max(np.abs(gradient[free]),initial=0.))
    success=bool(r.success)
    if selective and actual_kkt>5e-4:
        second=least_squares(f,r.x,jac=lambda q:problem.exact(q,frame(q)),bounds=(lo,hi),
                             method="trf",ftol=1e-9,xtol=1e-9,gtol=5e-6,max_nfev=max(2,120-r.nfev))
        fall=n2=int(second.nfev)
        success=bool(second.success)
        endpoint=second.x
        msg=second.message
    else:
        endpoint=r.x
        n2=fall=0
        msg=r.message
    return endpoint,dict(success=success,steps=int(r.nfev)+n2,branch_changes=toggles,
             raw_grad_before_polish=actual_kkt,polish=bool(fall),trace=trace,exit_message=msg)
