"""W46 paired P96 worker, one process and a private ordered map per CPU set."""
from compare45 import *
from worker_strict46 import generic
import traceback
def hard(fn,x,opt,dec,a,pool,d,label,resident):
    elapsed=[];st=[]
    def observe(phase,info):
        if phase=='start':st.append(clock())
        elif st:elapsed.append(clock()-st.pop())
    gc.callbacks.append(observe)
    t=clock()
    try:
        if a in ('A1','A2'):
            z,y,info,h=generic(x,opt,pool,15000,dec,d,a)
            extras={}
        else:
            engine=run_fit if a=='A3' else resident.fit
            z,y,info,m=engine(fn,x,opt,dec,'hard_original',SOLVER,label,d,False,0)
            assert not m['failure'] and not m['failed_evaluations'] and not m['unused_reservation_to_release'] and not m.get('uncertain_executed_rows')
            h=dict(rows=m['physical_scalar_evaluations'],denied=m['rejected_complete_fg'],trace=m['trace_sha'],values=m['objectives_sha'],nfev=m['optimizer_nfev'],fg=m['batch_invocations'])
            extras=m
    finally:
        gc.callbacks.remove(observe)
    dt=clock()-t
    meta=dict(physical=h['rows'],denied=h['denied'],states=h['trace'],objective_sha=h['values'],nfev=h['nfev'],fg=h['fg'],n=len(x),
       task=str(info['task']),warn=int(info['warnflag']),nit=int(info['nit']),x_end=digest(z),final_grad=digest(info['grad']),f_sha=digest(y),objective=float(y),
       gc_s=sum(elapsed),gc_events=elapsed,solver_s=dt,history=extras)
    return (z,y,info),meta
def snap():
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    return cpu()+r.ru_utime+r.ru_stime
def main(lane):
    home=RAW/lane;home.mkdir(exist_ok=False)
    cases=read(CFG/'locked-inputs.json')
    seal=read(CFG/'seal46.json')
    for name,h in seal['files'].items():assert sha((HOME/name).read_bytes())==h,name
    assert sorted(os.sched_getaffinity(0))==seal['cores'][lane]
    assert scipy.__version__=='1.16.3' and gc.isenabled() and os.environ['W44_KERNEL']=='strict'
    rows=read(CFG/'order.json')[lane]
    pool=Ordered(3)
    try:
        t=clock();backend=start(home/'init')
        dec=backend.geometry.original.DECODER;init=clock()-t
        cache=Resident()
        libs=threadpool_info()
        assert all(lib['num_threads']==1 for lib in libs)
        save(home/'boot.json',dict(init=init,ready=clock()-float(os.environ['LAUNCH']),pool=pool.startup,objects=cache.startup,
            affinity=sorted(os.sched_getaffinity(0)),worker_cores=[sorted(os.sched_getaffinity(pid)) for pid in pool.ids],
            libs=libs,version=sys.version,scipy=scipy.__version__,numpy=np.__version__,load=os.getloadavg(),time=time.time()))
        for k,job in enumerate(rows):
            case=cases[job['i']];a=job['arm'];protocol=job['protocol'];name=case['id']
            d=home/f'{k:04}_{protocol}_{a}_{name}';d.mkdir()
            mets=[];vectors=[];states=[]
            def wrapper(fn,x,**opt):
                sig=inputsign(x,opt)
                if protocol=='native':
                    ans,m,v,s=solve(fn,x,opt,dec,a,pool,d,name,resident=cache)
                    m.update(denied=0);vectors.append(v);states.append(s)
                else:
                    ans,m=hard(fn,x,opt,dec,a,pool,d,name,cache)
                m.update(same_seal=all(case['identity'][k]==v for k,v in sig.items()),signature=sig)
                mets.append(m)
                return ans
            before=pool.snapshot() if a=='A1' else []
            load=os.getloadavg();stamp=time.time()
            t=clock();u=snap()
            try:r=execute(backend,case,d,wrapper)
            except Exception:
                r=dict(status='DRIVER_EXCEPTION',error=traceback.format_exc())
            parent=snap()-u;wall=clock()-t
            after=pool.snapshot() if a=='A1' else []
            work=sum(v[1] for v in after)-sum(v[1] for v in before)
            delta=sum(v[2] for v in after)-sum(v[2] for v in before)
            rec=dict(**job,lane=lane,k=k,band=case['band'],id=name,seed=case['seed'],status=r['status'],time=stamp,load=load,
                 result=r,stage2=mets,wall_s=wall,core_s=parent+work,parent_s=parent,worker_s=work,worker_rows=delta,
                 clean=cache.clean(),leases=cache.runs,gc_enabled=gc.isenabled(),rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
            if states:save(d/'optimizer.json',states)
            for j,v in enumerate(vectors):np.savez_compressed(d/f'trace{j}.npz',**v)
            save(d/'receipt.json',rec)
            print(k,job['rep'],name,protocol,a,r['status'],round(wall,4),[(m['same_seal'],m['physical']) for m in mets],flush=True)
        save(home/'done.json',dict(n=len(rows),leases=cache.runs,clean=cache.clean(),end=time.time()))
    finally:pool.close()
if __name__=='__main__':main(sys.argv[1])
