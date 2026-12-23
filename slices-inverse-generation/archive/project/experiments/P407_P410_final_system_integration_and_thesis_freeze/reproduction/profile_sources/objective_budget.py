"""One frozen L-BFGS-B driver for the whole comparison matrix."""
from hashlib import sha256
from time import perf_counter
from pathlib import Path
import gzip
import json
import numpy as np
from scipy.optimize import _lbfgsb, _lbfgsb_py
from scipy.optimize._numdiff import _adjust_scheme_to_bounds
from study import Context,digest
from kernel import Kernel
from P403_Budget_Controller import BudgetController,BudgetStop

def steps(x,lo,hi,epsilon):
    x=np.asarray(x,dtype=np.float64)
    h=np.full_like(x,epsilon)
    zero=(x+h)==x
    if zero.any():
        direction=np.where(x>=0.,1.,-1.)
        h[zero]=(np.sqrt(np.finfo(float).eps)*direction*np.maximum(1.,abs(x)))[zero]
    h,_=_adjust_scheme_to_bounds(x,h,1,"1-sided",lo,hi)
    return x+h

def points(x,shift,ids):
    z=np.broadcast_to(x,(len(ids),len(x))).copy()
    z[np.arange(len(ids)),ids]=shift[ids]
    return z

def chunks(n,row,method,reserved):
    if method.startswith("k"):
        return min(n,int(method[1:]))
    if method.startswith("m") and method[1:].isdigit():
        # Budget has admitted the complete gradient, including the base.
        cap=int(method[1:])*1024
        if cap < row:raise MemoryError("one admitted row exceeds workspace bound")
        return min(n,cap//row,reserved)
    return n

def run_fit(fn,x0,opt,decoder,arm,orig_fit,case,dir_,verbose,solver_id,*,journal=None):
    opt=opt.copy()
    mode,method=arm.split("_",1)
    hard=mode in ("hard","cap","edge") or mode.startswith("budget")
    cap=15000 if mode=="hard" else 100 if mode=="cap" else int(mode.removeprefix("budget")) if mode.startswith("budget") else len(x0)+1
    if mode=="maxiter":opt["maxiter"]=1
    ctx=Context(opt["args"],opt)
    q=Kernel(ctx)
    lo,hi=np.asarray(opt["bounds"]).T
    accounting=BudgetController(cap if hard else None,journal=journal)
    native=method=="serial" and not hard
    opt_core=_lbfgsb.setulb
    orig_prepare=_lbfgsb_py._prepare_scalar_function
    native_coordinates=decoder.get_coordinates
    st=perf_counter()
    if method=="micro":
        from micro402 import inspect_context
        inspect_context(q,np.clip(x0,lo,hi),lo,hi,case,dir_,solver_id)
    if method=="memprobe":
        from memory404 import measure_one
        measure_one(q,np.clip(x0,lo,hi),lo,hi,case,dir_,solver_id)
    q.begin()
    started=setulb_started=perf_counter()
    order=np.arange(len(x0))
    if method=="reverse":
        order=order[::-1]
    elif method=="shuffle":
        order=np.random.default_rng(401406+solver_id).permutation(order)
    numeric=sha256()
    gradients=sha256()
    coordinates=sha256()
    objective=sha256()
    fg_events=[]
    states=[]
    timing=[]
    request=(0,0)
    accepted=None
    first=None
    inner=None
    last_eval=None
    current_owner=None
    physical_native=0
    native_bad=0
    objective_base_s=objective_perturb_s=setulb_wall_s=0.
    accepted_count=0

    def setulb(*args):
        nonlocal request,accepted,accepted_count,setulb_wall_s
        t0=perf_counter()
        opt_core(*args)
        setulb_wall_s+=perf_counter()-t0
        request=tuple(map(int,args[11]))
        if request[0]==1:
            accepted_count+=1
            accepted=(args[1].copy(),float(args[5]),args[6].copy())
        row=(request,digest(args[1]),float(args[5]),digest(args[6]),
             tuple(map(int,args[12][:])),tuple(map(int,args[14][:])))
        if verbose:states.append(row)
        numeric.update(repr(row).encode())

    def evaluation(fun,*,n=1,batch=False,perturbation=False):
        nonlocal physical_native,native_bad,objective_base_s,objective_perturb_s
        line=request==(3,302)
        if native:
            physical_native+=n
            accounting.emit("scalar",n,batch=False,perturbation=perturbation,line=line)
        else:
            accounting.start(n,batch=batch,perturbation=perturbation,line=line)
        objective_started=perf_counter()
        try:
            y=fun()
        except BaseException:
            if native:native_bad+=n
            else:accounting.complete(n,uncertain=batch)
            raise
        finally:
            if perturbation: objective_perturb_s+=perf_counter()-objective_started
            else: objective_base_s+=perf_counter()-objective_started
        bad=int(np.count_nonzero(~np.isfinite(y)))
        if native:native_bad+=bad
        else:accounting.complete(bad)
        return y

    def native_scalar(x,*args):
        value=evaluation(lambda:fn(x,*args),perturbation=not np.array_equal(x,current_owner))
        objective.update(np.float64(value).tobytes())
        return value

    def fg(x):
        nonlocal first,last_eval
        s=perf_counter()
        shifted=steps(x,lo,hi,opt["epsilon"])
        dx=shifted-x
        if not np.all(np.isfinite(dx)) or np.any(dx==0):
            raise FloatingPointError("invalid native difference denominator")
        accounting.reserve(len(x)+1)
        full=False
        try:
            z=float(evaluation(lambda:q.native(x)))
            result=np.empty_like(x)
            if method=="serial":
                for i in order:
                    i=int(i)
                    point=points(x,shifted,np.array([i]))[0]
                    result[i]=evaluation(lambda:q.native(point),perturbation=True)
            else:
                width=chunks(len(x),q.workspace_row(),method,accounting.reserved)
                kernel="original" if method=="original" else "numpy" if method=="numpy" else "unordered" if method=="unordered" else "ordered"
                for j in range(0,len(x),width):
                    ids=order[j:j+width]
                    perturb=points(x,shifted,ids)
                    result[ids]=evaluation(lambda:q.evaluate(perturb,kernel),n=len(ids),batch=True,perturbation=True)
            grad=(result-z)/dx
            if not np.all(np.isfinite(grad)) or not np.isfinite(z):
                raise FloatingPointError("non-finite frozen objective or full gradient")
            full=True
        finally:
            accounting.end(full)
        objective.update(np.asarray([z],dtype=np.float64).tobytes())
        objective.update(result.tobytes())
        if first is None:first=(x.copy(),z,grad.copy())
        last_eval=(z,grad)
        timing.append(perf_counter()-s)
        return z,grad

    class Proxy:
        def __init__(self,sf):
            self.sf=sf
        @property
        def nfev(self):
            return self.sf.nfev if hard or native else accounting.used
        def __getattr__(self,name):
            return getattr(self.sf,name)
        def fun_and_grad(self,x):
            nonlocal current_owner
            before=physical_native if native else accounting.used
            current_owner=np.array(x).copy()
            t=perf_counter()
            completed=False
            try:
                f,g=self.sf.fun_and_grad(x)
                completed=True
            finally:
                after=physical_native if native else accounting.used
                accounting.emit("fg",cache=completed and before==after and (native or last_eval is not None),
                                returned=completed)
            if native:timing.append(perf_counter()-t)
            row=(request,digest(x),float(f),digest(g))
            gradients.update(repr(row).encode())
            coordinates.update(bytes.fromhex(row[1]))
            if verbose:fg_events.append(row)
            return f,g

    def prepare(fun,initial,*args,**kwargs):
        nonlocal inner,current_owner
        current_owner=np.array(initial).copy()
        inner=orig_prepare(fun,initial,*args,**kwargs)
        return Proxy(inner)

    _lbfgsb.setulb=setulb
    _lbfgsb_py._prepare_scalar_function=prepare
    decoder.get_coordinates=lambda a,*unused:ctx.tree.lift(a)
    failure=None
    try:
        if native:
            endpoint,value,info=orig_fit(native_scalar,x0,**opt)
        else:
            opts=opt|dict(approx_grad=False,args=())
            if hard:opts["maxfun"]=10**9
            endpoint,value,info=orig_fit(fg,x0,**opts)
    except BudgetStop:
        selected=accepted if accepted is not None else first
        if selected is None:
            failure="PHYSICAL_BUDGET_BEFORE_INITIAL_FG"
            endpoint=np.array(x0);value=None
            info=dict(grad=np.full_like(x0,np.nan),nit=0,task=failure,funcalls=0,warnflag=1)
        else:
            endpoint,value,g=selected
            info=dict(grad=g,nit=accepted_count,
                      task="PHYSICAL_BUDGET_ATOMIC_FG",funcalls=inner.nfev if inner is not None else 1,warnflag=1)
    except Exception as error:
        failure=repr(error)
        endpoint=np.array(x0);value=None
        info=dict(grad=np.full_like(x0,np.nan),nit=0,task=failure,funcalls=inner.nfev if inner else 0,warnflag=2)
    finally:
        _lbfgsb.setulb=opt_core
        _lbfgsb_py._prepare_scalar_function=orig_prepare
        decoder.get_coordinates=native_coordinates
    elapsed=perf_counter()-started
    nfev=inner.nfev if inner is not None else int(physical_native if native else bool(accounting.used))
    njev=inner.ngev if inner is not None else int(bool(accounting.used))
    accounting.emit("solver",nfev=nfev,njev=njev)
    sums=replay(accounting.events)
    sums["failed_evaluations"]+=native_bad
    # Hashes of native FG exclude ScalarFunction's eager initial call from the
    # returned optimizer sequence; preserve eager calls separately in objective.
    if verbose or failure is not None:
        with gzip.open(dir_/f"trace_{solver_id}.json.gz","wt",compresslevel=2) as stream:
            json.dump(dict(budget=accounting.events,states=states,fg=fg_events),stream,separators=(",",":"),allow_nan=False)
    summary=dict(**sums,profile_base_objective_s=objective_base_s,
        profile_perturbation_objective_s=objective_perturb_s,profile_fortran_setulb_s=setulb_wall_s,
        profile_solver_and_fd_overhead_s=max(0.,elapsed-objective_base_s-objective_perturb_s-setulb_wall_s),
        x0_sha=digest(x0),
        x_end_sha=digest(endpoint),gradient_sha=digest(info["grad"]),target_sha=digest(opt["args"][2]),
        bounds_sha=digest(opt["bounds"]),f_end=float(value) if value is not None else None,nit=info["nit"],task=info["task"],
        warnflag=info["warnflag"],solver_dimension=len(x0),opt_maxfun=opt["maxfun"],physical_budget=cap if hard else None,
        physical_stop_nfev=info["funcalls"],stage2_wall_s=elapsed,init_s=started-st,
        trace_sha=numeric.hexdigest(),point_trace_sha=coordinates.hexdigest(),
        grad_trace_sha=gradients.hexdigest(),objectives_sha=objective.hexdigest(),
        workspace_bound_bytes=q.tr["workspace_bound_bytes"],batch_max_s=q.tr["batch_max_s"],
        working_array_estimated_bytes=q.tr["working_array_estimated_bytes"],
        median_fg_s=float(np.median(timing)) if timing else None,
        projected_grad=float(np.linalg.norm(endpoint-np.clip(endpoint-info["grad"],lo,hi),np.inf)) if failure is None else None,
        failure=failure)
    return endpoint,value,info,summary

def replay(events):
    tx=[x for x in events if x["event"]!="scalar"]
    result=BudgetController.recover(tx)
    for r in events:
        if r["event"]=="scalar":
            for key,coeff in (("physical_scalar_evaluations",1),("physical_lower_bound",1),
                              ("perturbation_evaluations",r["perturbation"]),("line_search_evaluations",r["line"])):
                result[key]=result.get(key,0)+int(coeff)*r["n"]
    for label in ("logical_fun_requests","physical_scalar_evaluations","batch_invocations","gradient_requests",
                  "perturbation_evaluations","line_search_evaluations","cache_hits","failed_evaluations",
                  "retry_evaluations","optimizer_nfev","optimizer_njev","rejected_complete_fg"):
        result.setdefault(label,0)
    return result
