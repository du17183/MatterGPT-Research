"""Single-owner hard-budget control on recorded initializations. Helpers from W44."""
from compare45 import solve, Resident
import csv,random
from runtime44 import *
from scipy.optimize import _lbfgsb,_lbfgsb_py
import strict44
from pools44 import Ordered
from scipy.optimize._numdiff import approx_derivative
import threading,gzip,importlib.util,collections
from concurrent.futures import ThreadPoolExecutor
from P403_Budget_Controller import BudgetController
spec=importlib.util.spec_from_file_location('p407_budget',next(ARCH.glob('P407_*/src/objective_budget.py')))
extended=importlib.util.module_from_spec(spec);spec.loader.exec_module(extended)
OUT=RAW/(sys.argv[1] if len(sys.argv)>1 else 'budget')
OUT.mkdir(exist_ok=False)
def inspect(folder,h):
    t=json.load(gzip.open(folder/'trace_0.json.gz'))
    ev=t['budget']
    count=lambda name:sum(r['n'] for r in ev if r['event']==name)
    by=collections.Counter(r['event'] for r in ev)
    actual=count('scalar')+count('dispatch')
    assert count('dispatch')==count('completed') and actual==h['physical_scalar_evaluations']
    assert not any(r.get('failed') or r.get('uncertain') for r in ev)
    assert actual%(h['solver_dimension']+1)==0
    assert not count('reserved') or count('reserved')==count('dispatch')
    assert by['denied']==h['rejected_complete_fg']
    return dict(rows=actual,denied=by['denied'],batches=h['batch_invocations'],nfev=h['optimizer_nfev'],
       reserve_left=count('reserved')-count('dispatch'),inflight=count('dispatch')-count('completed'),
       calls=by['scalar']+by['dispatch'],fg=actual//(h['solver_dimension']+1),task=h['task'],nit=h['nit'],
       x=digest_from(h),n=h['solver_dimension'],trace=h['trace_sha'],initial=h['x0_sha'],bounds=h['bounds_sha'],
       journal_sha=sha((folder/'trace_0.json.gz').read_bytes()),stop_count=h['physical_stop_nfev'],events=by)
def digest_from(h):
    return [h['x_end_sha'],h['gradient_sha'],h['f_end']]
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
def generic(x,opt,pool,cap,dec,folder):
    budget=Cap(cap);order=[];fvals=[];states=[]
    before=pool.snapshot(opt['args'])
    ctx=Context(opt['args'],opt);prev=dec.get_coordinates
    dec.get_coordinates=lambda a,*u:ctx.tree.lift(a)
    n=len(x);lo,hi=np.array(opt['bounds']).T
    accepted=[];inner=[];calls=0;first=None
    def native(z):return dec.func(z,*ctx.a)
    def m(unused,it):
        pts=list(it);assert len(pts)==n
        out=pool.apply(pts);fvals.extend(out)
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
    delta=sum(a[2] for a in pool.snapshot())-sum(a[2] for a in before)
    assert delta==n*len(order) and delta+len(order)==len(fvals)==budget.done==budget.billed<=cap
    assert not budget.outstanding
    save(folder/'worker-events.json',dict(ledger=budget.log,fg=order,states=states,worker_rows=delta))
    return dict(rows=budget.done,denied=budget.denied,batches=len(order),nfev=inner[0].nfev if inner else 0,
      callback_attempts=calls,worker_rows=delta,calls=len(fvals),reserve_left=budget.outstanding,inflight=0,fg=len(order),task=task,nit=nit,
      x=[digest(z),digest(g),y],n=n,trace=sha(''.join(map(repr,states)).encode()),values=digest(fvals))
def test():
    cases=read(CFG/'locked-inputs.json')
    for name,h in read(CFG/'sealed.json')['sources'].items():assert sha((HOME/name).read_bytes())==h
    inputs=[(r['id'],RAW/'admission'/r['id']) for r in cases]
    inputs.append(('p403',EXPS/'innovation2-b3-baselines-wave44/raw/check/test1/0'))
    rng=random.Random(450317);rng.shuffle(inputs)
    pool=Ordered(3)
    serial=[];checks=[];entries=[]
    try:
        dec=core.SLICES(relax_model='none')
        cache=Resident()
        for name,d in inputs:
            x,opt=pickle.loads((d/'input.pkl').read_bytes())
            assert all(read(d/'identity.json')[k]==v for k,v in inputsign(x,opt).items())
            n=len(x);k=n+1;home=OUT/name;home.mkdir()
            baseline=home/'D01';baseline.mkdir()
            _,ref,arr,states=solve(dec.func,x,opt,dec,'A0',None,baseline,name)
            save(baseline/'d01.json',ref);np.savez_compressed(baseline/'trace.npz',**arr)
            save(baseline/'optimizer.json',states)
            serial.append(dict(id=name,**ref))
            limits=[15000,n,k,2*k-1,2*k]
            if name=='p403':limits.extend([1,100,3000])
            rng.shuffle(limits)
            for cap in limits:
                mode='hard' if cap==15000 else 'cap' if cap==100 else 'edge' if cap==k else 'budget'+str(cap)
                fit=extended.run_fit if mode.startswith('budget') else run_fit
                results={};journal={}
                def original(a):
                    saveat=home/f'{cap}-{a}';saveat.mkdir()
                    args=(dec.func,x,opt,dec,mode+'_original',SOLVER,name,saveat,True,0)
                    if a=='A5':
                        z,v,info,h=cache.fit(*args,original=fit)
                    else:
                        z,v,info,h=fit(*args)
                    save(saveat/'receipt.json',h)
                    trace=json.load(gzip.open(saveat/'trace_0.json.gz'))
                    journal[a]=sha(json.dumps(trace,sort_keys=True).encode())
                    assert h['physical_budget']==cap
                    assert h['failed_evaluations']==0 and cache.clean()
                    return inspect(saveat,h)|dict(values=h['objectives_sha'])
                arms=['A3','A5','A1'];rng.shuffle(arms)
                for a in arms:
                    data=generic(x,opt,pool,cap,dec,home/f'{cap}-A1') if a=='A1' else original(a)
                    data.update(method=a,cap=cap,id=name)
                    results[a]=data
                    assert data['rows']<=cap and data['rows']==data['fg']*k and not data['reserve_left'] and not data['inflight']
                    if a=='A1':assert data['worker_rows']+data['fg']==data['rows']
                    entries.append(data)
                eq=lambda a,b: [f for f in ('rows','denied','task','x','nit','trace','values','fg','batches','nfev') if results[a][f]!=results[b][f]]
                record=dict(id=name,n=n,cap=cap,rows=results['A5']['rows'],denied=results['A5']['denied'],task=results['A5']['task'],
                   exact_events=journal['A3']==journal['A5'],diff_frozen=' '.join(eq('A5','A3')),diff_workers=' '.join(eq('A5','A1')),clean=cache.clean())
                checks.append(record)
                save(home/str(cap)/'summary.json',dict(rows=results,relation=record,trace_sha=journal))
            print(name,n,ref['physical'],len(limits),sum(bool(v['diff_workers'] or v['diff_frozen'] or not v['exact_events']) for v in checks),flush=True)
        save(OUT/'strict.json',entries)
        save(OUT/'d01.json',serial)
        save(OUT/'checks.json',checks)
        with (OUT/'checks.csv').open('w') as f:
            w=csv.DictWriter(f,fieldnames=list(checks[0]));w.writeheader();w.writerows(checks)
        print('completed',len(checks),cache.runs,cache.clean())
    finally:
        pool.close()
if __name__=='__main__':test()
