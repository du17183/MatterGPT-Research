"""Secondary P96 hard protocol. No bulk log writes inside any FG."""
from compare45 import solve, Resident, D01, cpu, resource, gc
import csv,random
from runtime44 import *
from scipy.optimize import _lbfgsb,_lbfgsb_py
import strict44
from pools44 import Ordered
from scipy.optimize._numdiff import approx_derivative
import threading,gzip,importlib.util,collections
from concurrent.futures import ThreadPoolExecutor
from P403_Budget_Controller import BudgetController
class Deny(Exception):pass
class Cap:
    """Only this parent issues tickets; workers cannot decrement local copies."""
    def __init__(self,limit):
        self.lock=threading.Lock();self.limit=limit;self.billed=self.outstanding=self.done=self.denied=0;self.log=[]
    def take(self,n):
        with self.lock:
            if self.billed+n>self.limit:
                self.denied+=1;self.log.append(['denied',n]);raise Deny
            self.billed+=n;self.outstanding+=n;self.log.append(['issue',n])
    def complete(self,n):
        with self.lock:
            assert self.outstanding>=n
            self.outstanding-=n;self.done+=n;self.log.append(['done',n])
def generic(x,opt,pool,cap,dec,folder,arm):
    budget=Cap(cap);order=[];fvals=[];states=[]
    if arm=='A1':pool.snapshot(opt['args'])
    obj=D01(opt,dec);ctx=obj.c;prev=dec.get_coordinates
    dec.get_coordinates=lambda a,*u:ctx.tree.lift(a)
    n=len(x);lo,hi=np.array(opt['bounds']).T
    accepted=[];inner=[];calls=0;first=None
    def native(z):return dec.func(z,*ctx.a)
    def m(unused,it):
        pts=list(it);assert len(pts)==n
        out=pool.apply(pts) if arm=='A1' else obj.evaluate(np.array(pts),'numpy')
        fvals.extend(out)
        return out[:,None]
    def fg(z):
        nonlocal calls,first
        calls+=1;budget.take(n+1)
        y=float(native(z));fvals.append(y)
        g=approx_derivative(native,z,method='2-point',abs_step=opt['epsilon'],bounds=(lo,hi),f0=y,workers=m)
        assert np.all(np.isfinite(g)) and np.isfinite(y)
        budget.complete(n+1);order.append([digest(z),y,digest(g)])
        if first is None:first=(z.copy(),y,g.copy())
        return y,g
    old=_lbfgsb.setulb;prep=_lbfgsb_py._prepare_scalar_function
    def wrapped(*a):
        old(*a)
        if a[11][0]==1:accepted.append((a[1].copy(),float(a[5]),a[6].copy()))
        states.append((tuple(map(int,a[11])),digest(a[1]),float(a[5]),digest(a[6]),tuple(map(int,a[12])),tuple(map(int,a[14]))))
    def capture_sf(*a,**kw):
        obj=prep(*a,**kw);inner.append(obj);return obj
    _lbfgsb.setulb=wrapped;_lbfgsb_py._prepare_scalar_function=capture_sf
    try:
        z,y,info=SOLVER(fg,x,**(opt|dict(approx_grad=False,args=(),maxfun=10**9)))
        task=info['task'];g=info['grad'];nit=info['nit']
    except Deny:
        nit=len(accepted)
        if first is None:task='PHYSICAL_BUDGET_BEFORE_INITIAL_FG';z=x;y=None;g=np.full_like(x,np.nan)
        else:
            task='PHYSICAL_BUDGET_ATOMIC_FG'
            z,y,g=accepted[-1] if accepted else first
    finally:
        _lbfgsb.setulb=old;_lbfgsb_py._prepare_scalar_function=prep;dec.get_coordinates=prev
    assert len(fvals)==budget.done==budget.billed<=cap
    assert not budget.outstanding
    return z,y,dict(grad=g,nit=nit,task=task,funcalls=inner[0].nfev if inner else 0,warnflag=1 if budget.denied else info['warnflag']),dict(rows=budget.done,denied=budget.denied,trace=sha(''.join(map(repr,states)).encode()),values=digest(fvals),nfev=inner[0].nfev,fg=len(order))
from threadpoolctl import threadpool_info
import resource
from time import process_time
for n,h in read(CFG/'sealed.json')['sources'].items():assert sha((HOME/n).read_bytes())==h
design=read(CFG/'strict-p96.json')
assert sha(Path(__file__).read_bytes())==design['source']
cases=read(CFG/'locked-inputs.json')
out=RAW/'strict-p96';out.mkdir(exist_ok=False)
pool=Ordered(3)
try:
    backend=start(out/'init');decoder=backend.geometry.original.DECODER;resident=Resident()
    assert all(e['num_threads']==1 for e in threadpool_info())
    assert sorted(os.sched_getaffinity(0))==[2,4,6,12]
    save(out/'boot.json',dict(pool=pool.startup,objects=resident.startup,libs=threadpool_info()))
    def snap():
        child=resource.getrusage(resource.RUSAGE_CHILDREN)
        return child.ru_utime+child.ru_stime+process_time()
    for k,job in enumerate(design['order']):
        case=cases[job['index']];arm=job['arm']
        name=case['id'];d=out/f'{k:03}_{arm}_{name}'
        data=[]
        def wrapper(fn,x,**opt):
            sig=inputsign(x,opt)
            assert all(case['identity'][u]==v for u,v in sig.items())
            ts=clock()
            if arm in ('A1','A2'):z,y,info,h=generic(x,opt,pool,15000,decoder,d,arm)
            else:
                engine=run_fit if arm=='A3' else resident.fit
                z,y,info,m=engine(fn,x,opt,decoder,'hard_original',SOLVER,name,d,False,0)
                assert not m['failure'] and not m['failed_evaluations'] and not m['unused_reservation_to_release']
                h=dict(rows=m['physical_scalar_evaluations'],denied=m['rejected_complete_fg'],trace=m['trace_sha'],values=m['objectives_sha'],nfev=m['optimizer_nfev'],fg=m['batch_invocations'])
            h.update(solver_s=clock()-ts,task=info['task'],nit=info['nit'],x=[digest(z),digest(info['grad']),y])
            data.append(h)
            return z,y,info
        a=pool.snapshot() if arm=='A1' else []
        load=os.getloadavg()
        t=clock();u=snap()
        r=execute(backend,case,d,wrapper)
        parent=snap()-u;wall=clock()-t
        b=pool.snapshot() if arm=='A1' else []
        delta=sum(v[2] for v in b)-sum(v[2] for v in a)
        workers=sum(v[1] for v in b)-sum(v[1] for v in a)
        save(d/'receipt.json',dict(id=name,arm=arm,ordinal=k,index=job['index'],band=case['band'],stage2=data,
            result=r,wall_s=wall,parent_s=parent,core_s=parent+workers,workers_s=workers,worker_rows=delta,load=load))
        print(k,name,arm,r['status'],round(wall,4),[s['rows'] for s in data],flush=True)
        assert resident.clean() and gc.isenabled()
        assert all(s['rows']==s['fg']*(case['identity']['d']+1)<=15000 for s in data)
        if arm=='A1':assert delta==sum(s['rows']-s['fg'] for s in data)
finally:pool.close()
