"""Full-gradient replay and multiprocessing strip controls on preregistered tapes."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from time import perf_counter,process_time
from statistics import median
import json
import numpy as np
from scipy.optimize import fmin_l_bfgs_b,_lbfgsb
from scipy.optimize._numdiff import approx_derivative
from derivatives import GeometryDerivatives,exact_step_points
from study import R,C,D,panel,out,bit,digest
CTX=None
def task_cost(x):
    wall=perf_counter()
    y=CTX.native(x)
    return y,perf_counter()-wall
def mpbench(job):
    global CTX
    r,t,c=job
    lo,hi=np.asarray(t["opts"]["bounds"]).T
    x=np.clip(t["x0"],lo,hi)
    clock=perf_counter()
    points,delta=exact_step_points(x,lo,hi)
    setup=perf_counter()-clock
    CTX=GeometryDerivatives(c)
    st=perf_counter()
    with ProcessPoolExecutor(max_workers=2) as pool:
        t0=perf_counter()
        first=list(pool.map(task_cost,points,chunksize=max(1,len(points)//2)))
        c0=perf_counter()-t0
        t0=perf_counter()
        second=list(pool.map(task_cost,points,chunksize=max(1,len(points)//2)))
        c1=perf_counter()-t0
    total=perf_counter()-st
    base=[CTX.native(z) for z in points]
    return dict(case_id=r["case_id"],d=len(points),arm="multiprocess_CPU_2",stencil_setup_s=setup,spawn_ipc_first_s=c0,
       warm_map_s=c1,executor_wall_s=total,input_xy_bytes=points.nbytes,
       process_f_kernel_sum_s=sum(d for _,d in second),probe_count=len(points),
       points_bitwise=bit(base,[v for v,_ in first]) and bit(base,[v for v,_ in second]),resource="spawn via kernel fork on same host plus IPC")
def dotrace(r,t,c,arm):
    q=GeometryDerivatives(c)
    lo,hi=np.asarray(t["opts"]["bounds"]).T
    ids=[];compare=[];
    nfg=0
    fmode=arm=="D01"
    orig=_lbfgsb.setulb
    def observer(*a,**k):
        y=orig(*a,**k)
        task=tuple(map(int,a[11]))
        if task[0] in (1,3,4,5,8):
            ids.append((task,digest(a[1]),digest(a[5]),digest(a[6])))
        return y
    def fg(x):
        nonlocal nfg
        nfg+=1
        if arm=="B6":return q.vector_forward(x,lo,hi,"ordered_c")
        return q.adaptive(x,lo,hi,{"scaled": "scaled", "relative": "relative", "central": "central"}[arm])
    x0=np.asarray(t["x0"])
    start=perf_counter();cpu=process_time()
    _lbfgsb.setulb=observer
    try:x,y,info=fmin_l_bfgs_b(q.native if fmode else fg,x0,**(t["opts"]|{"approx_grad":fmode}))
    finally:_lbfgsb.setulb=orig
    dt=perf_counter()-start;ct=process_time()-cpu
    trhash=sha256(json.dumps(ids).encode()).hexdigest()
    return dict(case_id=r["case_id"],arm=arm,nfev=info["funcalls"],nit=info["nit"],task=info["task"],
        joint_calls=nfg,original_F=q.native(x),reported_F=y,reference_F=t["output"]["f"],exact_x=bit(x,t["output"]["x"]),
        logical_F=q.tr["native_scalar_F"]+q.tr["batch_trial_points"]-1,source_x_hash=digest(x),reverse_communication_digest=trhash,
        trace_length=len(ids),wall_s=dt,cpu_s=ct,full_pipeline=False)
def job(params):
    r,t,c,arm=params
    return dotrace(r,t,c,arm)
def main():
    all_=list(panel())
    chosen=[next(x for x in all_ if x[0]["stratum"]==s and len(x[1]["x0"])>10) for s in ("fast","slow","failure")]
    bench=[mpbench(job) for job in chosen]
    out(C/"P350_Multiprocess_FD.csv",bench)
    with ProcessPoolExecutor(max_workers=5) as ex:
        res=list(ex.map(job,[(*x,a) for x in chosen for a in ("D01","B6","relative","scaled","central")]))
    ref={x["case_id"]:x["reverse_communication_digest"] for x in res if x["arm"]=="D01"}
    for item in res:item["trace_matches_D01"]=item["reverse_communication_digest"]==ref[item["case_id"]]
    out(C/"P350_Adaptive_Stage2_Convergence.csv",res)
    print("supplement",len(bench),len(res),[x for x in res if x["arm"]=="B6"],flush=True)
if __name__=="__main__":main()
