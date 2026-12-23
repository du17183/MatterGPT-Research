"""D01-D08 on archived objective probes, with loggable finite-difference costs."""
from functools import lru_cache
from pathlib import Path
from time import perf_counter_ns
from collections import defaultdict
import numpy as np
from scipy.optimize import fmin_l_bfgs_b
from slices.core import SLICES
from audit_stage import R,A,profiled,csv_write
from p315_intervention import tape_for
from algebra import OrderedTree,lower_terms,point_args
from experiment_utils import run,compare_values

OUT=R/"manifests"

def exact(a,b):return np.array_equal(np.asarray(a).view(np.uint64),np.asarray(b).view(np.uint64)),float(np.max(abs(np.asarray(a)-np.asarray(b)),initial=0.))
def compare_terms(a,b):return compare_values(a,b,atol=1e-10)

def per_case(r,t,rows,support):
    args=point_args(t)
    n=args[7]; a=args[6]; c=args[5]
    x=np.array(t["obj_probes"][0]["x"],dtype=float)
    d=len(x)-3*(n-1)
    s=SLICES(relax_model="none")
    pp=OrderedTree(n,args[8],args[9])
    pmat=pp.matrix(len(a))
    def pack(x):
        m,z=s.convert_params(x,args[0],n-1,args[19],args[20])
        return m,np.vstack((c,z)) if z is not None else c
    g,arcargs=pack(x)
    arc=a@arcargs
    run(rows,"D01",r,{"native_scan":lambda:s.get_coordinates(arc,n,args[8],args[9]),
       "ordered_each_path":lambda:pp.independent(arc),"numpy_path_matrix":lambda:pmat@arc,"compiled_parent":lambda:pp.lift(arc)},exact)
    gram=(arc@g)@arc.T
    i,j=args[3]
    y=gram[i,j];target=args[2][i,j]; diag=np.asarray(i)==np.asarray(j)
    w=np.asarray(args[4])*args[17]
    sigma=np.array(args[12])[i,1]
    k=args[13]
    def terms():
        q=[]
        for h in range(len(y)):
            error=y[h]-target[h]
            q.append(error**2+4*k*(sigma[h]/np.sqrt(max(y[h],1e-10)))**12
                if diag[h] else w[h]*error**2)
        return q
    run(rows,"D02",r,{"native_terms":lambda:sum(terms(),0.),"numpy_sum":lambda:np.sum(terms()),
      "numpy_ordered_prefix":lambda:np.add.accumulate([0.,*terms()])[-1],
      "compiled_ordered":lambda:lower_terms(y,target,w,sigma,diag,k)},compare_terms)
    # Compare the first up-to-eight actual unresolved cocycle axes.
    loc=np.arange(d,min(len(x),d+8),dtype=int)
    if len(loc)==0:return
    shifted=np.broadcast_to(x,(len(loc),len(x))).copy()
    step=1e-8
    shifted[np.arange(len(loc)),loc]+=step
    changed=shifted[np.arange(len(loc)),loc]-x[loc]
    cpos=len(c)+(loc-d)//3
    dim=(loc-d)%3
    def native_arc():
        return np.stack([a@pack(v)[1] for v in shifted])
    def split_affine():
        b=a[:,:len(c)]@c
        return np.stack([b+a[:,len(c):]@v[d:].reshape(-1,3) for v in shifted])
    def rank1():
        out=np.broadcast_to(arc,(len(loc),*arc.shape)).copy()
        for i,j in enumerate(dim):out[i,:,j]+=changed[i]*a[:,cpos[i]]
        return out
    run(rows,"D03",r,{"dense_recompute":native_arc,"partitioned_dense":split_affine,
                     "batched_dense":lambda:EMAIL_REDACTED([pack(v)[1] for v in shifted]),"rank1":rank1})
    p=np.asarray(args[10],dtype=int).reshape(-1,2)
    # Certificate for a fixed perturbation box; a bound accounts for every active variable.
    if len(p):
        norms0=np.array(args[11])[:,0]
        L=args[15]
        coord=pp.lift(arc)@L
        d0=coord[p[:,0]]-coord[p[:,1]]
        sens=(pmat[p[:,0]]-pmat[p[:,1]])@a[:,len(c):]
        radius=max(abs(changed),default=step)*np.max(np.abs(sens),axis=1)*np.linalg.norm(L,2)
        allowed=(np.linalg.norm(d0,axis=1)-radius)<=norms0+1e-12
        raw_coords=np.stack([pp.lift(q)@L for q in native_arc()])
        def norm(q):return np.linalg.norm(q[:,p[:,0]]-q[:,p[:,1]],axis=-1)
        def all_pairs():return norm(raw_coords)<norms0
        def explicit():
            return np.stack([np.linalg.norm(v[p[:,0]]-v[p[:,1]],axis=1)<norms0 for v in raw_coords])
        def filter_all():
            result=np.zeros((len(raw_coords),len(p)),dtype=bool)
            ps=p[allowed]
            result[:,allowed]=np.linalg.norm(raw_coords[:,ps[:,0]]-raw_coords[:,ps[:,1]],axis=-1)<norms0[allowed]
            return result
        run(rows,"D04",r,{"dense_all":all_pairs,"explicit_per_probe":explicit,
            "full_stencil_truth":lambda:np.vstack([all_pairs()[j] for j in range(len(loc))]),"certified_contact_set":filter_all})
        support.append(dict(case_id=r["case_id"],direction="D04",possible=len(p),selected=int(allowed.sum()),
                            active=int(all_pairs().any(0).sum()),exact=np.array_equal(all_pairs(),filter_all())))
    def g0():
        return np.stack([((a@pack(v)[1])@pack(v)[0])@(a@pack(v)[1]).T for v in shifted])
    def grouped():
        q=native_arc()
        return np.stack([v@g@v.T for v in q])
    def g_batch():
        q=EMAIL_REDACTED([pack(v)[1] for v in shifted])
        return (q@g)@np.swapaxes(q,-1,-2)
    run(rows,"D05",r,{"full_point":g0,"reuse_stencil_metric":grouped,
                    "einsum":lambda:np.einsum("nki,ij,nlj->nkl",native_arc(),g,native_arc(),optimize=True),
                    "batched_dot":g_batch},loops=3)
    def meter_native():return np.stack([pack(v)[0] for v in shifted])
    def pure_cache():
        dd={}
        z=[]
        for v in shifted:
            key=v.tobytes()
            if key not in dd:dd[key]=pack(v)[0]
            z.append(dd[key])
        return np.stack(z)
    def metric_key():
        vals={}
        z=[]
        for v in shifted:
            key=v[:d].tobytes()
            if key not in vals:vals[key]=pack(v)[0]
            z.append(vals[key])
        return np.stack(z)
    run(rows,"D07",r,{"convert_all":meter_native,"global_x_cache":pure_cache,
        "precomputed_constant_nonmetric":lambda:np.broadcast_to(g,(len(shifted),*g.shape)),
        "metric_key_cache":metric_key},exact)
    if len(a)>0:
        flags=np.all(a[:,len(c):]==0.,axis=0)
        svals=np.linalg.norm(a[:,len(c):],axis=0)
        support.append(dict(case_id=r["case_id"],direction="D08",possible=len(flags),selected=int(flags.sum()),
          active=float(np.min(svals,initial=float("inf"))),exact=True))
        run(rows,"D08",r,{"exact_zero_column":lambda:flags,"numeric_tolerance":lambda:svals<1e-10,
             "scalar_zero_column":lambda:np.array([all(v==0 for v in col) for col in a[:,len(c):].T]),
             "sparse_nnz":lambda:np.count_nonzero(a[:,len(c):],axis=0)==0})

def memo(r,t):
    args=point_args(t); n=args[7]
    if n>10:return []
    s=SLICES(relax_model="none")
    f=s.func
    opts=dict(bounds=t["bounds"],approx_grad=True,maxfun=15000,maxiter=15000)
    result={}
    for mode in ("native","small_lru","memo"):
        stats=dict(calls=0,computed=0)
        cache={}
        loader=None
        def calc(x):
            stats["computed"]+=1
            return f(x,*args)
        @lru_cache(maxsize=32)
        def lru(key):
            return calc(np.frombuffer(key,dtype=float))
        def wrapped(x):
            stats["calls"]+=1
            if mode=="native":return calc(x)
            key=x.tobytes()
            if mode=="small_lru":return lru(key)
            if key not in cache:cache[key]=calc(x)
            return cache[key]
        start=perf_counter_ns()
        val=fmin_l_bfgs_b(wrapped,np.asarray(t["x0"],dtype=float),**opts)
        elapsed=perf_counter_ns()-start
        result[mode]=dict(x=val[0],final=val[1],warn=val[2]["warnflag"],cost=elapsed,**stats)
    ref=result["native"]
    return [dict(case_id=r["case_id"],stratum=r["stratum"],direction="D06",arm=k,repeat=0,
                 wall_ns=d["cost"],cpu_ns=None,loops=1,correctness=np.array_equal(d["x"],ref["x"]) and d["final"]==ref["final"],
                 numeric_error=abs(d["final"]-ref["final"]),calls=d["calls"],computed=d["computed"],warn=d["warn"])
                 for k,d in result.items()]

def main():
    rows=[];support=[];memo_done=0;errors=[]
    for r,trace,d in profiled():
        t=tape_for(d)
        if "obj_probes" not in t:continue
        try:
            per_case(r,t,rows,support)
            if memo_done<8 and r["stratum"] in ("fast","failure") and r["n"]<=10:
                rows.extend(memo(r,t));memo_done+=1
        except Exception as exc:
            errors.append(dict(case_id=r["case_id"],error=repr(exc)))
    csv_write(OUT/"stage2_pilots.csv",rows)
    csv_write(OUT/"stage2_support.csv",support)
    if errors:csv_write(OUT/"stage2_pilot_failures.csv",errors)
    print("stage2 rows",len(rows),"errors",errors,"memo",memo_done,flush=True)
if __name__=="__main__":main()
