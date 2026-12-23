"""Minimal observations around the real SciPy driver. No changes to the B3 source."""
from runtime44 import *
import strict44
from resident45 import Resident
from pools44 import Ordered
from time import process_time as cpu
import resource, subprocess
from scipy.optimize import _lbfgsb, _lbfgsb_py
from threadpoolctl import threadpool_info
import warnings
warnings.filterwarnings('ignore',message='.*fork.*')
from collections import Counter
import gc
class D01:
    def __init__(self,opt,decoder):
        self.c=Context(opt['args'],opt)
        self.tr=Counter()
        self.decoder=decoder
    def native(self,z):
        return self.decoder.func(z,*self.c.a)
    def evaluate(self,pts,tag):
        assert tag=='numpy'
        return Kernel.batch(self,pts,tag)

def scalar_solve(x,opt,q,arm,pool,physical,fg_ms):
    prev=_lbfgsb_py._minimize_lbfgsb
    last=0.
    def fun(z):
        nonlocal last
        if len(physical)%(len(x)+1)==0:last=clock()
        y=q.native(z)
        physical.append(y)
        if len(physical)%(len(x)+1)==0:fg_ms.append((clock()-last)*1000)
        return y
    def ordered(unused,it):
        pts=list(it)
        assert len(pts)==len(x)
        if arm=='A1':out=pool.apply(pts)
        else:out=q.evaluate(np.array(pts),'numpy')
        physical.extend(out)
        fg_ms.append((clock()-last)*1000)
        return out[:,None]
    def via_workers(*args,**kwargs):
        return prev(*args,**kwargs,workers=ordered)
    try:
        if arm=='A1':pool.snapshot(opt['args'])
        if arm!='A0':_lbfgsb_py._minimize_lbfgsb=via_workers
        return SOLVER(fun,x,**(opt|dict(args=())))
    finally:_lbfgsb_py._minimize_lbfgsb=prev

def solve(fn,x,opt,decoder,arm,pool,d,label,resident=None,legacy=False):
    old=_lbfgsb.setulb
    states=[]; grads=[]; coords=[]; vals=[]; physical=[];elapsed_fg=[]
    # Snapshot the complete optimizer state summary *after* each driver step.
    def observe(*a):
        if a[11][0]==3:
            grads.append(a[6].copy());coords.append(a[1].copy());vals.append(float(a[5]))
        old(*a)
        states.append((tuple(map(int,a[11])),digest(a[1]),float(a[5]),digest(a[6]),
                       tuple(map(int,a[12])),tuple(map(int,a[14]))))
    gc_elapsed=[];gc_start=[]
    def gc_evt(phase,info):
        if phase=='start':gc_start.append(clock())
        elif gc_start:gc_elapsed.append(clock()-gc_start.pop())
    gc.callbacks.append(gc_evt)
    t=clock()
    _lbfgsb.setulb=observe
    history={}
    try:
        if arm in ('A3','A5') or legacy:
            orig_native,orig_eval=Kernel.native,Kernel.evaluate
            last=0.
            def native(self,*a,**kw):
                nonlocal last
                last=clock();y=orig_native(self,*a,**kw);physical.append(y);return y
            def evaluate(self,*a,**kw):
                y=orig_eval(self,*a,**kw);physical.extend(y);elapsed_fg.append((clock()-last)*1000);return y
            try:
                Kernel.native,Kernel.evaluate=native,evaluate
                engine=resident.fit if arm=='A5' else run_fit
                z,v,info,history=engine(fn,x,opt,decoder,'native_serial' if legacy else 'native_original',SOLVER,label,d,False,0)
                if history['failure']:raise RuntimeError(history['failure'])
            finally:
                Kernel.native,Kernel.evaluate=orig_native,orig_eval
            if legacy:physical=[]
        else:
            q=D01(opt,decoder)
            before_coords=decoder.get_coordinates
            decoder.get_coordinates=lambda a,*unused:q.c.tree.lift(a)
            try:z,v,info=scalar_solve(x,opt,q,arm,pool,physical,elapsed_fg)
            finally:decoder.get_coordinates=before_coords
    finally:
        _lbfgsb.setulb=old
        gc.callbacks.remove(gc_evt)
    secs=clock()-t
    trace=sha(''.join(map(repr,states)).encode())
    if history:assert trace==history['trace_sha']
    n=len(x);cost=history.get('physical_scalar_evaluations',len(physical))
    if not legacy:
        assert cost==len(physical)==len(elapsed_fg)*(n+1),(arm,n,cost,len(physical),len(elapsed_fg),info["funcalls"])
        if arm not in ('A3','A5'):assert info['funcalls']==cost
        else:assert digest(physical)==history['objectives_sha']
    meta=dict(solver_s=secs,gc_s=sum(gc_elapsed),gc_events=gc_elapsed,n=n,task=str(info['task']),warn=int(info['warnflag']),nit=int(info['nit']),objective=float(v),
      nfev=history.get('optimizer_nfev',info['funcalls']),stop_count=info['funcalls'],physical=cost,
      callbacks=cost if arm in ('A0','A1') else 2*(cost//(n+1)),
      fg=cost//(n+1),batches=0 if arm=='A0' else cost//(n+1),grad_call_ms=np.median(elapsed_fg) if elapsed_fg else None,
      grad_inclusive_ms=secs*1000/(cost//(n+1)),states=trace,point_sha=digest(coords),gradient_sha=digest(grads),
      objective_sha=digest(physical) if not legacy else history['objectives_sha'],x_end=digest(z),final_grad=digest(info['grad']),f_sha=digest(v),history=history)
    arrays=dict(x=coords,g=grads,f=vals,objectives=physical,x_end=z,g_end=info['grad'],elapsed_fg_ms=elapsed_fg)
    return (z,v,info),meta,arrays,states

def main(mode,tag):
    assert mode=='main' and gc.isenabled() and os.environ['W44_KERNEL']=='strict'
    home=RAW/tag
    home.mkdir(exist_ok=False)
    cases=read(CFG/'locked-inputs.json')
    rows=read(CFG/'schedule.json') if mode=='main' else [dict(index=i,arm=a,rep=0) for i in [0,4,8] for a in ['A0','A3']]
    pool=None
    if mode=='main':
        assert scipy.__version__=='1.16.3'
        for name,h in read(CFG/'sealed.json')['sources'].items():assert sha((HOME/name).read_bytes())==h,name
        pool=Ordered(read(CFG/'micro.json')['winner'])
    t=clock()
    backend=start(home/'init')
    dec=backend.geometry.original.DECODER
    init=clock()-t
    resident=Resident()
    libs=threadpool_info()
    assert not any(a['num_threads']!=1 for a in libs)
    assert sorted(os.sched_getaffinity(0))==[2,4,6,12]
    save(home/'boot.json',dict(init=init,cold_since_module=clock()-START,since_launcher=clock()-float(os.environ['LAUNCH']),
      resident_startup=resident.startup,resident_cpu=resident.core,worker_startup=pool and pool.startup,pids=pool and pool.ids,cpu=sorted(os.sched_getaffinity(0)),lib=libs,
      python=sys.version,scipy=scipy.__version__,numpy=np.__version__,solver=str(SOLVER),load=os.getloadavg()))
    monitor=subprocess.Popen([sys.executable,'-Bu',str(HOME/'src/monitor44.py')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    assert monitor.stdout.readline().strip()=='ready'
    def send(s):
        monitor.stdin.write(s+'\n');monitor.stdin.flush()
    def snap():
        r=resource.getrusage(resource.RUSAGE_CHILDREN)
        return np.array([cpu(),r.ru_utime+r.ru_stime])
    try:
        for num,task in enumerate(rows):
            i=task['index'];row=cases[i];arm=task['arm'];d=home/f'{num:03}_{arm}_{row["id"]}';d.mkdir()
            meta=[];artifacts=[];events=[]
            def wrapper(fn,x,**opt):
                sig=inputsign(x,opt)
                expect={k:row['identity'][k] for k in sig}
                ans,details,arr,state=solve(fn,x,opt,dec,arm,pool,d,row['id'],resident=resident)
                meta.append(details|dict(signature=sig,same_seal=sig==expect,lease_count=resident.runs,clean=resident.clean(),gc_on=gc.isenabled()))
                artifacts.append(arr);events.append(state)
                return ans
            ids=[os.getpid()]+(pool.ids if arm=='A1' else [])
            send(' '.join(map(str,ids)));assert monitor.stdout.readline().strip()=='ready'
            a=pool.snapshot() if arm=='A1' else []
            load=os.getloadavg()
            t=clock();u=snap()
            r=execute(backend,row,d,wrapper)
            spent=snap()-u;wall=clock()-t
            send('end')
            rss,total,samples=map(float,monitor.stdout.readline().split())
            b=pool.snapshot() if arm=='A1' else []
            cost=sum(s[1] for s in b)-sum(s[1] for s in a)
            count=sum(s[2] for s in b)-sum(s[2] for s in a)
            if arm=='A1':assert count==sum(m['fg']*m['n'] for m in meta)
            # Keep all attempts, not just structures accepted by the frozen checker.
            rec=dict(**task,ordinal=num,id=row['id'],band=row['band'],status=r['status'],wall_s=wall,
                p96_s=r['wall_s'],cpu_parent_s=spent[0],cpu_reaped_s=spent[1],cpu_workers_s=cost,
                core_s=sum(spent)+cost,worker_rows=count,peak_rss_parent_MiB=rss,peak_rss_active_sum_MiB=total,
                memory_samples=samples,load=load,stage2=meta,result=r,events=backend.geometry.observer.events)
            save(d/'receipt.json',rec)
            for k,arr in enumerate(artifacts):np.savez_compressed(d/f'trace{k}.npz',**arr)
            save(d/'optimizer.json',events)
            print(num,row['id'],arm,r['status'],round(wall,4),[(m['same_seal'],m['physical'],round(m['solver_s'],4)) for m in meta],flush=True)
            if not meta:
                print('check',r.get('diagnostics',{}).get('legacy_traceback'),flush=True)
            if (meta and not all(m['same_seal'] and m['clean'] and m['gc_on'] for m in meta)):
                raise RuntimeError('Precondition changed; retained attempt')
        save(home/'completed.json',dict(calls=resident.runs,clean=resident.clean(),gc_enabled=gc.isenabled(),requests=len(rows)))
    finally:
        send('exit');monitor.wait()
        if pool:pool.close()
if __name__=='__main__':main(*sys.argv[1:])
