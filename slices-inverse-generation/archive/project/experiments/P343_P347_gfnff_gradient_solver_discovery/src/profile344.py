"""Frozen-stage inventory, live FG replay, finite differences, and reference checks."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import perf_counter_ns,process_time_ns
import sys
import numpy as np
import scipy
from scipy.optimize._numdiff import approx_derivative
from scipy.optimize import fmin_l_bfgs_b
from scipy.optimize import _differentiable_functions as sdf
from slices.core import SLICES
from geometry import GeometryObjective
from common import R,B,A,OLD,PRE,states,jd,rows,out,args,error,bit,safe,md,sh

def vlong(model,x):
    """Evaluate matching smooth branch in longdouble using the actual unrounded input data."""
    q=np.asarray(x,dtype=np.longdouble)
    d=q[:model.k][model.groups]
    root=np.sqrt(d)
    metric=np.array(model.corr,dtype=np.longdouble)*root[:,None]*root[None,:]
    metric[np.diag_indices(3)]=d
    z=q[model.k:].reshape(-1,3)
    arcs=np.array(model.c,dtype=np.longdouble)+np.asarray(model.t,dtype=np.longdouble)@z
    val=np.sum((arcs@metric)[model.i]*arcs[model.j],axis=1)
    u=(val-np.asarray(model.target,dtype=np.longdouble))
    squared=np.sum(np.asarray(model.w,dtype=np.longdouble)*u*u)
    if model.kb:
        v=np.maximum(val[model.bond],np.longdouble("1e-10"))
        squared+=4*np.longdouble(model.kb)*np.sum((np.asarray(model.bsig,dtype=np.longdouble)/np.sqrt(v))**12)
    if len(model.pairs):
        shift=(np.asarray(model.pc,dtype=np.longdouble)+np.asarray(model.pt,dtype=np.longdouble)@z)@np.asarray(model.scaled,dtype=np.longdouble)
        distance=np.maximum(np.sqrt(np.sum(shift**2,axis=1)),np.longdouble("1e-8"))
        k=distance<model.cut
        squared+=4*np.longdouble(model.ku)*np.sum((np.asarray(model.sig[k],dtype=np.longdouble)/distance[k])**12)
    return squared

def high_grad(model,x,lo,hi,scale=3e-6):
    """Fourth-order central or one-sided three-point, no step outside the actual box."""
    x=np.asarray(x,dtype=np.longdouble)
    v0=vlong(model,x)
    g=[]
    for i,y in enumerate(x):
        mag=np.longdouble(scale*max(1,abs(y)))
        d=np.zeros(len(x),dtype=np.longdouble);d[i]=mag
        if y-2*mag>=lo[i] and y+2*mag<=hi[i]:
            g.append((-vlong(model,x+2*d)+8*vlong(model,x+d)-8*vlong(model,x-d)+vlong(model,x-2*d))/(12*mag))
        else:
            d[i]=min(mag,max(hi[i]-y,y-lo[i])/2)
            if hi[i]-y<y-lo[i]:d[i]*=-1
            g.append((-3*v0+4*vlong(model,x+d)-vlong(model,x+2*d))/(2*d[i]) if d[i] else 0.)
    return np.asarray(g,dtype=float)

def complexity(m):
    return dict(n=m.n,edges=m.ne,d=m.nv,jac_support_density=float(np.count_nonzero(m.t)/max(m.t.size,1)),
                pair_count=len(m.pairs),bond_angle_slots=len(m.i))

def fg_joint_live(task):
    r,t=task
    a=args(t);solver=SLICES(relax_model="none")
    x=np.asarray(t["x0"]);options=dict(t["opts"])
    original=sdf.approx_derivative
    trace=[]
    phase=False
    count=Counter()
    energy_ns=Counter()
    cpu_ns=Counter()
    def f(pt):
        z=perf_counter_ns();c=process_time_ns()
        y=solver.func(pt,*a)
        k="fd_probe" if phase else "base"
        count[k]+=1
        energy_ns[k]+=perf_counter_ns()-z
        cpu_ns[k]+=process_time_ns()-c
        return y
    def fd(*args,**kwargs):
        nonlocal phase
        old=count["fd_probe"];s=perf_counter_ns();phase=True
        try:return original(*args,**kwargs)
        finally:
            phase=False
            trace.append(dict(probes=count["fd_probe"]-old,elapsed_ns=perf_counter_ns()-s))
    start=perf_counter_ns()
    sdf.approx_derivative=fd
    try:result=fmin_l_bfgs_b(f,x,**options)
    finally:sdf.approx_derivative=original
    duration=perf_counter_ns()-start
    n=result[2]["funcalls"]
    assert sum(count.values())==n
    q=B/"FG_live";q.mkdir(exist_ok=True)
    import json
    (q/(r["case_id"]+".json")).write_text(json.dumps(trace)+"\n")
    return dict(case_id=r["case_id"],stratum=r["stratum"],nfev=n,gradient_calls=len(trace),fd_calls=count["fd_probe"],base_calls=count["base"],
       same_original_x=bit(result[0],t["output"]["x"]),same_original_f=result[1]==t["output"]["f"],same_historical_count=n==t["output"]["info"]["funcalls"],
       fd_total_ns=sum(z["elapsed_ns"] for z in trace),fd_f_ns=energy_ns["fd_probe"],base_f_ns=energy_ns["base"],
       fd_cpu_ns=cpu_ns["fd_probe"],base_cpu_ns=cpu_ns["base"],total_ns=duration,status=result[2]["task"])

def probes(task):
    r,t=task
    m=GeometryObjective(args(t))
    a=args(t);d=SLICES(relax_model="none")
    lo,hi=np.asarray(t["opts"]["bounds"]).T
    records=[];directions=[];profile=[]
    for phase,x in (("initial",np.clip(t["x0"],lo,hi)),("terminal",np.asarray(t["output"]["x"]))):
        counts=0;samples=[]
        sig=m.branch_signature(x)
        def f(p):
            nonlocal counts
            counts+=1
            if not np.array_equal(m.branch_signature(p),sig):samples.append(np.flatnonzero(p!=x).size)
            return d.func(p,*a)
        def untraced(p):
            nonlocal counts
            counts+=1
            return d.func(p,*a)
        f0=d.func(x,*a)
        gh=high_grad(m,x,lo,hi);gh2=high_grad(m,x,lo,hi,scale=1.5e-6)
        for key,method,h in (("native_2point","2-point",1e-8),("forward_smaller","2-point",1e-9),("forward_larger","2-point",1e-6),
                              ("box_central_1e-4","3-point",1e-4),("box_central_1e-6","3-point",1e-6),("box_central_1e-8","3-point",1e-8),
                              ("scaled_2point","2-point",np.sqrt(np.finfo(float).eps)*np.maximum(1,abs(x))),
                              ("P6_joint","analytic",0),("longdouble_half","analytic_high",0)):
            counts=0;b=perf_counter_ns()
            if method=="analytic":p6,g=m.analytic(x)
            elif method=="analytic_high":g=gh2
            else:g=approx_derivative(untraced,x,method=method,abs_step=h,bounds=(lo,hi),f0=f0)
            cost=perf_counter_ns()-b;probe_count=counts
            counts0=counts;samples.clear()
            if method not in ("analytic","analytic_high"):approx_derivative(f,x,method=method,abs_step=h,bounds=(lo,hi),f0=f0)
            records.append(dict(case_id=r["case_id"],stratum=r["stratum"],phase=phase,policy=key,h=str(h) if np.isscalar(h) else f'{np.min(h):.6g}..{np.max(h):.6g}',
                 num_f=probe_count,joint_calls=int(method=="analytic"),wall_ns=cost,branch_changed_probes=len(samples),f_native=f0,
                 p6_f_minus_native=(float(p6-f0) if method=="analytic" else None),bound_contact=int(np.sum((x==lo)|(x==hi))),**complexity(m),**error(g,gh)))
        rng=np.random.default_rng(344)
        _,g=m.analytic(x)
        for i in range(3):
            y=rng.normal(size=len(x))
            y[(x-lo<2e-4)|(hi-x<2e-4)]=0
            if not np.linalg.norm(y):
                directions.append(dict(case_id=r["case_id"],phase=phase,direction=i,state="NO_INTERIOR_DIRECTION"))
                continue
            y/=np.linalg.norm(y)
            ref=float(np.dot(y,g))
            for h in (1e-4,1e-5,1e-6):
                pp=x+h*y;mm=x-h*y
                vp=d.func(pp,*a);vm=d.func(mm,*a)
                central=(vp-vm)/(2*h)
                directions.append(dict(case_id=r["case_id"],phase=phase,direction=i,h=h,directional_analytic=ref,
                     native_central=central,absolute_difference=abs(central-ref),relative_difference=abs(central-ref)/max(1e-20,abs(central)),
                     branch_same=bool(np.array_equal(m.branch_signature(pp),sig) and np.array_equal(m.branch_signature(mm),sig)),**complexity(m)))
        meter=Counter()
        def hook(name,fn):
            def y(*a,**b):
                t=perf_counter_ns()
                try:return fn(*a,**b)
                finally:meter[name]+=perf_counter_ns()-t
            return y
        q=SLICES(relax_model="none")
        for k in ("convert_params","get_coordinates","all_distances"):setattr(q,k,hook(k,getattr(q,k)))
        quiet=[]
        for j in range(12):
            s=perf_counter_ns();q.func(x,*a);meter["F"]+=perf_counter_ns()-s
        for j in range(12):
            s=perf_counter_ns();d.func(x,*a);quiet.append(perf_counter_ns()-s)
        for k,value in meter.items():
            profile.append(dict(case_id=r["case_id"],phase=phase,operation=k,elapsed_ns=int(value),calls=12,
                               untraced_F_median_ns=float(np.median(quiet)),**complexity(m),
                               dense_Gram_model_bytes=m.ne**2*8,dense_coordinate_distance_model_bytes=m.n**2*(3+1)*8,
                               memory_used_scope="operand-size lower envelope, not peak malloc"))
    return records,directions,profile

def historical():
    hist=rows(OLD/"P340_lbfgsb_gfnff_algorithm_analysis/P340_LBFGSB_Profile.csv")
    ts={r["case_id"]:t for r,t in states()}
    cs={r["case_id"]:r for r in rows(OLD/"P338_d01_p6_fair_comparison/P338_Cache_Analysis.csv") if r["arm"]=="B3" and r["regime"]=="cold"}
    result=[]
    for r in hist:
        if r["called"]!="True":
            result.append(dict(**r,fd_extra=None,base_f=None,identity_derived="not reached"))
            continue
        t=ts[r["case_id"]];d=len(t["x0"])
        g=int(r["gradients_from_FG"]);f=int(r["nfev"]);line=int(r["line_search_fg"]);final=len(t.get("iterates",[]))
        assert f==(d+1)*g and g==line+1
        seq=t["reverse_communication"]
        block=[];current=0
        for p in seq:
            if p["task"]=="(3, 302)":current+=1
            elif p["task"].startswith("(1,"):
                block.append(current);current=0
        result.append(dict(**r,nvars=d,fd_extra=d*g,base_f=g,initial_fd=d,line_search_base_calls=line,
             fd_under_linesearch=d*line,accepted_iteration_trace=final,ls_trials_per_accepted=";".join(map(str,block)),
             exact_memo_hits_p338=int(cs[r["case_id"]]["objective_hits"]),identity_derived="dimension × FG; live check separately"))
    return result

def main():
    print("Versions",scipy.__version__,np.__version__,sys.version,flush=True)
    data=list(states())
    historical_rows=historical()
    out(B/"P344_Gradient_Cost_Analysis.csv",historical_rows)
    out(B/"P344_Convergence_Profile.csv",historical_rows)
    out(B/"P344_Stage_Runtime.csv",rows(PRE/"P314_p96_source_and_runtime_audit/P314_Stage_Timing.csv"))
    # deterministic first/last entered per stratum, same source tape and x.
    live=[]
    for k in ("fast","slow","failure"):
        ss=[p for p in data if p[0]["stratum"]==k]
        if ss:live.extend(ss[:1]+ss[-1:] if len(ss)>1 else ss)
    with ProcessPoolExecutor(max_workers=6) as pool:
        f=pool.submit(worker_fg_all,live)
        probe=list(pool.map(probes,data))
        p,q,s=map(list,zip(*probe))
        out(B/"P344_Finite_Difference_Analysis.csv",[v for rr in p for v in rr])
        out(B/"P344_Gradient_Accuracy.csv",[v for rr in q for v in rr])
        out(B/"P344_Objective_Function_Profile.csv",[v for rr in s for v in rr])
        live=f.result()
    out(B/"P344_Live_FG_Reconciliation.csv",live)
    print("Live reconciled",len(live),sum(int(r["fd_calls"]) for r in live),flush=True)
def worker_fg_all(jobs):return [fg_joint_live(j) for j in jobs]
if __name__=="__main__":main()
