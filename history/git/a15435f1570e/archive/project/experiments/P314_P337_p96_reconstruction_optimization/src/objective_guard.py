"""Check actual Stage2 complete objective/finite-difference before making equivalence claims."""
import numpy as np
from slices.core import SLICES
from audit_stage import R,profiled,csv_write
from p315_intervention import tape_for
from algebra import OrderedTree,lower_terms,point_args
from experiment_utils import run

def float_guard(a,b):
    error=np.abs(a-b)
    return bool(np.array_equal(a.view(np.uint64),b.view(np.uint64))),float(error.max(initial=0))

def check(r,t,rows,receipts):
    s=SLICES(relax_model="none")
    args=point_args(t)
    n=args[7]
    plan=OrderedTree(n,args[8],args[9])
    T=args[6];C=args[5]
    ind=np.array(args[3])
    i,j=ind; diag=i==j
    wt=np.asarray(args[4])*args[17]
    sig=np.asarray(args[12])[i,1]
    target=args[2][i,j]
    p=np.array(args[10],dtype=int).reshape(-1,2)
    rs=np.array(args[11],dtype=float).reshape(-1,2)
    x=np.asarray(t["obj_probes"][0]["x"])
    size=len(x)
    row=np.identity(size)[:min(size,16)]
    probes=np.r_[x[None],x+row*1e-8]
    def cap(g,arc,mode):
        L=(arc@g)@arc.T
        y=L[i,j]
        acc=np.float64(lower_terms(y,target,wt,sig,diag,args[13]))
        if len(p):
            pos=plan.lift(arc)@args[15]
            dist=s.all_distances(pos,pos)
            for zz,(a,b) in enumerate(p):
                d=max(dist[a,b],1e-8)
                if d<rs[zz,0]:
                    acc+=4*args[14]*(rs[zz,1]/d)**12
        return acc
    def fused(x):
        g,z=s.convert_params(x,args[0],n-1,args[19],args[20])
        return cap(g,EMAIL_REDACTED((C,z)) if z is not None else T@C,"fused")
    def near_rank1():
        g,z=s.convert_params(x,args[0],n-1,args[19],args[20])
        base=EMAIL_REDACTED((C,z)) if z is not None else T@C
        off=size-3*(n-1)
        y=[]
        for h,v in enumerate(probes):
            q=h-1
            if q<off or z is None:
                a,b=s.convert_params(v,args[0],n-1,args[19],args[20])
                y.append(cap(a,EMAIL_REDACTED((C,b)) if b is not None else T@C,"fused"))
            else:
                mat=base.copy()
                j=(q-off)//3
                k=(q-off)%3
                mat[:,k]+=T[:,len(C)+j]*(v[q]-x[q])
                y.append(cap(g,mat,"fused"))
        return np.array(y)
    def raw():return np.array([s.func(v,*args) for v in probes])
    def fused_many():return np.array([fused(v) for v in probes])
    original=raw()
    for tag,y in [("compiled_ordered_objective",fused_many()),("plus_rank1_objective",near_rank1())]:
        f,err=float_guard(original,y)
        h=(probes[1:]-x).sum(axis=1)
        dv=(original[1:]-original[0])/h
        dq=(y[1:]-y[0])/h
        receipts.append(dict(case_id=r["case_id"],mode=tag,probes=len(y),bitwise=f,max_f_error=err,
            max_fd_error=float(np.abs(dv-dq).max(initial=0)),equal_gradient=bool(np.array_equal(dv,dq))))
    run(rows,"D02",r,{"whole_native":raw,"whole_compiled_and_lift":fused_many,
             "whole_plus_rank1":near_rank1},float_guard,loops=1,repeats=3)

def main():
    rows=[];receipts=[];errors=[]
    for r,_,d in profiled():
        t=tape_for(d)
        if "obj_probes" not in t:continue
        try:check(r,t,rows,receipts)
        except Exception as err:errors.append(dict(case_id=r["case_id"],error=repr(err)))
    for k,v in [("objective_guard",receipts),("objective_guard_timings",rows),("objective_guard_failures",errors)]:
        csv_write(R/"manifests"/(k+".csv"),v)
    print("Complete objective cross-check",len(receipts),len(rows),errors,flush=True)
if __name__=="__main__":main()
