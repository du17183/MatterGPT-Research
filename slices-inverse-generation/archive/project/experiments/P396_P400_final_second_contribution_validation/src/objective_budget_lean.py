"""P96 physical-probe accounting around the locked SciPy L-BFGS-B driver."""
from collections import Counter
from hashlib import sha256
from time import perf_counter
import gzip
import json

import numpy as np
from scipy.optimize import _lbfgsb, _lbfgsb_py
from derivatives import GeometryDerivatives, exact_step_points
from study import Context, digest


class BudgetStop(Exception):
    pass


class ScalarView:
    """Expose a chosen nfev convention to the unchanged SciPy termination branch."""
    def __init__(self, native, probe, expose_physical):
        self.native = native
        self.probe = probe
        self.expose_physical = expose_physical

    @property
    def nfev(self):
        return self.probe.count["physical_scalar_evaluations"] if self.expose_physical else self.native.nfev

    def fun_and_grad(self, x):
        start = self.probe.count["physical_scalar_evaluations"]
        y, g = self.native.fun_and_grad(x)
        cached = self.probe.count["physical_scalar_evaluations"] == start
        self.probe.grad_event(x, y, g, cached)
        return y, g

    def __getattr__(self, name):
        return getattr(self.native, name)


class Ledger:
    def __init__(self, x, opt, arm, case, verbose):
        self.count = Counter()
        self.events = []
        self.grads = []
        self.trace_hash = sha256()
        self.points_hash = sha256()
        self.verbose = verbose
        self.arm = arm
        self.case = case
        self.it = 0
        self.request = (0, 0)
        self.base_vec = np.asarray(x)
        self.native_starts = 0
        self.native_budget = opt.get("maxfun", 15000)
        self.selected = None
        self.fg_details = []
        self.gradient_times = []

    def physical(self, x, y, elapsed, *, direction, delta, batch):
        c = self.count
        c["physical_scalar_evaluations"] += 1
        if direction is not None:
            c["perturbation_evaluations"] += 1
        else:
            c["base_evaluations"] += 1
        if self.request == (3, 302):
            c["line_search_physical"] += 1
        if y is None:
            c["failed_evaluations"] += 1
        if self.verbose:
            self.events.append(dict(case=self.case, arm=self.arm, iteration=self.it,
               request=self.request, gradient=len(self.grads), sequence=c["physical_scalar_evaluations"],
               x_hash=digest(x), direction=direction, step=delta, batch=batch, objective=y,
               cache_hit=False, actual=True, seconds=elapsed, shared_batch_wall=(batch is not None)))

    def grad_event(self, x, y, g, cached):
        if not self.verbose:
            self.count["gradient_requests"] += 1
            self.count["optimizer_lookup_cache_hits"] += cached
            return
        record=(digest(x), digest(np.asarray(g)), float(y), self.request)
        self.trace_hash.update(repr(record).encode())
        self.points_hash.update(repr((record[0],self.request)).encode())
        if self.verbose:
            self.grads.append(dict(iteration=self.it, request=self.request, x=record[0],
                                   g=record[1], f=record[2], actual_physical=self.count["physical_scalar_evaluations"],
                                   cached_fg=cached))
        self.count["gradient_requests"] += 1
        self.count["optimizer_lookup_cache_hits"] += cached

    def save(self, out):
        if not self.verbose:return
        out.parent.mkdir(parents=True,exist_ok=True)
        with gzip.open(out,"wt",compresslevel=2) as f:
            for e in self.events:
                f.write(json.dumps(e,separators=(",",":"),allow_nan=False)+"\n")
        return dict(gradient_events=self.grads,trace_files=str(out))


def run_fit(fn, x0, opt, decoder, arm, orig_fit, case, dir_, verbose, solver_id):
    args=opt["args"]
    ctx=Context(args,opt)
    lo,hi=np.asarray(opt["bounds"]).T
    q=GeometryDerivatives(ctx)
    tracer=Ledger(x0,opt,arm,case,verbose)
    base_coords=decoder.get_coordinates
    setulb=_lbfgsb.setulb
    prepare=_lbfgsb_py._prepare_scalar_function
    binary=opt["maxfun"]
    mode,method=arm.split("_",1)
    hard=mode in ("hard","cap")
    legacy=mode=="legacy"
    if mode=="cap":binary=opt["test_cap"] if "test_cap" in opt else 100
    x_first, f_last, g_last=None, None, None
    n_requested={}
    rawfun=None
    grad_clock=0.
    solver=Ctr=tracer.count

    def set_step(*bound):
        nonlocal x_first,f_last,g_last,grad_clock
        setulb(*bound)
        tracer.request=tuple(map(int,bound[11]))
        if tracer.request[0]==3:
            if grad_clock and method=="native":
                tracer.gradient_times.append(perf_counter()-grad_clock)
                grad_clock=0.
            solver["line_search_requests"]+=tracer.request[1]==302
        if tracer.request[0]==1:
            tracer.it+=1
            tracer.selected=(bound[1].copy(),float(bound[5]),bound[6].copy())
            solver["accepted_iterations"]+=1

    def wrap_legacy_f(point,*rest):
        nonlocal grad_clock
        if not verbose:
            try:
                return fn(point,*rest)
            except BaseException:
                solver["failed_evaluations"] += 1
                raise
            finally:
                solver["physical_scalar_evaluations"] += 1
        t0=perf_counter()
        if grad_clock==0.:grad_clock=t0
        k=n_requested.get(tracer.request,0)
        d=np.flatnonzero(np.asarray(point)!=tracer.base_vec)
        if not len(d):
            direction=None
            step=0.
        elif len(d)==1:
            direction=int(d[0]); step=float(point[direction]-tracer.base_vec[direction])
        else:
            direction=None; step=0.
        try:
            value=float(fn(point,*rest))
            tracer.physical(point,value,perf_counter()-t0,direction=direction,delta=step,batch=None)
            return value
        except BaseException:
            tracer.physical(point,None,perf_counter()-t0,direction=direction,delta=step,batch=None)
            raise

    def tracked_prepare(fun, initial, *a, **kw):
        nonlocal rawfun
        inner=prepare(fun,initial,*a,**kw)
        rawfun=inner
        return ScalarView(inner,tracer,expose_physical=(not legacy and not hard))

    def limit_group(size):
        if hard and solver["physical_scalar_evaluations"]+size>binary:
            solver["rejected_complete_fg"]+=1
            raise BudgetStop

    def explicit_fg(x):
        nonlocal x_first, f_last, g_last
        start=perf_counter()
        pts,delta=exact_step_points(x,lo,hi,step=opt["epsilon"])
        limit_group(len(pts)+1)
        solver["logical_fun_requests"]+=1
        f0=float(q.native(x))
        solver["physical_scalar_evaluations"]+=1
        solver["base_evaluations"]+=1
        if tracer.request==(3,302):
            solver["line_search_physical"]+=1
        samples=np.empty(len(pts),dtype=np.float64)
        if method=="serial":
            for j,pt in enumerate(pts):
                t=perf_counter()
                val=float(q.native(pt))
                samples[j]=val
                tracer.physical(pt,val,perf_counter()-t,direction=j,delta=float(delta[j]),batch=None)
        else:
            order=np.arange(len(pts)) if method!="reverse" else np.arange(len(pts)-1,-1,-1)
            one=8*(len(ctx.U)**2+9+6*len(ctx.U)+len(ctx.i)+len(ctx.pairs))
            width= len(pts) if method!="tiled" else min(len(pts),max(1,(512*1024)//one))
            for i in range(0,len(pts),width):
                g=order[i:i+width]
                start_batch=perf_counter()
                beta=q.batch(pts[g],policy="numpy" if method=="numpy" else "ordered_c")
                seconds=perf_counter()-start_batch
                solver["batch_invocations"]+=1
                samples[g]=beta
                if verbose:
                    for j,val in zip(g,beta,strict=True):
                        tracer.physical(pts[j],float(val),seconds,direction=int(j),delta=float(delta[j]),batch=solver["batch_invocations"])
                else:
                    solver["physical_scalar_evaluations"]+=len(g)
                    solver["perturbation_evaluations"]+=len(g)
                    if tracer.request==(3,302):
                        solver["line_search_physical"]+=len(g)
                    solver["failed_evaluations"]+=int(np.count_nonzero(~np.isfinite(beta)))
        grad=np.divide(samples-f0,delta,out=np.zeros_like(delta),where=delta!=0)
        if not np.all(np.isfinite(grad)) or not np.isfinite(f0):
            raise FloatingPointError("Non-finite frozen objective")
        if x_first is None:x_first=np.array(x).copy(),f0,grad.copy()
        f_last,g_last=f0,grad.copy()
        tracer.gradient_times.append(perf_counter()-start)
        return f0,grad

    if method=="native":
        original_proxy=tracked_prepare
        def prepare_native(fun, initial, *a, **kw):
            tracer.base_vec=np.array(initial).copy()
            view=original_proxy(fun,initial,*a,**kw)
            previous=view.fun_and_grad
            def tracked(z):
                tracer.base_vec=np.array(z).copy()
                return previous(z)
            view.fun_and_grad=tracked
            return view
        patch=prepare_native
    else:
        patch=tracked_prepare
    _lbfgsb.setulb=set_step
    _lbfgsb_py._prepare_scalar_function=patch
    decoder.get_coordinates=lambda a,*u:ctx.tree.lift(a)
    solve=perf_counter()
    try:
        if method=="native":
            z,v,info=orig_fit(wrap_legacy_f,x0,**opt)
        else:
            opts=opt|dict(approx_grad=False,args=())
            if hard:opts["maxfun"]=10**9
            try:
                z,v,info=orig_fit(explicit_fg,x0,**opts)
            except BudgetStop:
                state=tracer.selected or x_first
                if state is None:
                    raise RuntimeError("No complete initial FG within physical capacity")
                z,v,g=state
                info=dict(grad=g,task="PHYSICAL_BUDGET_ATOMIC_FG",warnflag=1,nit=tracer.it,
                          funcalls=rawfun.nfev if rawfun is not None else solver["logical_fun_requests"])
    finally:
        _lbfgsb.setulb=setulb
        _lbfgsb_py._prepare_scalar_function=prepare
        decoder.get_coordinates=base_coords
    elapsed=perf_counter()-solve
    if grad_clock and method=="native":
        tracer.gradient_times.append(perf_counter()-grad_clock)
    out=dir_/f"objective_{solver_id}.jsonl.gz"
    extra=tracer.save(out) or {}
    c=dict(solver)
    for k in ("logical_fun_requests","physical_scalar_evaluations","batch_invocations","perturbation_evaluations",
              "line_search_requests","line_search_physical","failed_evaluations","rejected_complete_fg","retry_evaluations"):
        c.setdefault(k,0)
    if method=="native":c["logical_fun_requests"]=c["gradient_requests"]
    summary=dict(c,x0_sha=digest(x0),x_end_sha=digest(z),gradient_sha=digest(info["grad"]),
       target_sha=digest(args[2]),bounds_sha=digest(opt["bounds"]),f_end=float(v),nit=info["nit"],task=info["task"],
       warnflag=info["warnflag"],solver_dimension=len(x0),opt_maxfun=opt["maxfun"],physical_budget=binary,
       optimizer_nfev=info["funcalls"],optimizer_native_nfev=rawfun.nfev if rawfun is not None else None,
       optimizer_njev=rawfun.ngev if rawfun is not None else None,
       execution_preparation_s=0.0,stage2_wall_s=elapsed,grad_s=sum(tracer.gradient_times),
       median_fg_s=float(np.median(tracer.gradient_times)) if tracer.gradient_times else None,
       working_array_estimated_bytes=q.tr["working_array_estimated_bytes"],
       output_objective_evaluations=0,trace_sha=tracer.trace_hash.hexdigest(),point_trace_sha=tracer.points_hash.hexdigest(),
       projected_grad=float(np.linalg.norm(z-np.clip(z-info["grad"],lo,hi),np.inf)),**extra)
    return z,v,info,summary
