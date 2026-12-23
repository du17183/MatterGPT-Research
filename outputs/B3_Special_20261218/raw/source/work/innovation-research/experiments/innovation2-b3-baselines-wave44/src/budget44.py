"""W44 separate CPU budget experiments. Load two unmodified archived frontends."""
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
archive={}
for file in sorted((P406/'raw/p403_witness').glob('*/*/trace_0.json.gz')):
    h=read(file.parent/'receipt.json')['optimizer'][0]
    archive[file.parent.name]=inspect(file.parent,h)
assert len(archive)==10
for k,c in [('hard',14985),('native',15022),('cap',74),('edge',37)]:
    assert all(archive[k+'_'+a]['rows']==c for a in ('ordered','serial'))
save(OUT/'p403.json',archive)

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
def contention(pool,dec,x,opt):
    n=len(x);ctx=Context(opt['args']);prev=dec.get_coordinates;dec.get_coordinates=lambda a,*u:ctx.tree.lift(a)
    lo,hi=np.array(opt['bounds']).T;z=np.clip(x,lo,hi)
    sh=steps(z,lo,hi,opt['epsilon'])
    pts=np.broadcast_to(z,(n,n)).copy();np.fill_diagonal(pts,sh)
    def run(b3):
        runs=[]
        for i in range(12):
            bc=BudgetController(n+1) if b3 else Cap(n+1)
            gate=threading.Barrier(4);lock=threading.Lock()
            from P403_Budget_Controller import BudgetStop
            def test(_):
                gate.wait()
                if b3:
                    # Serialized owner as required by the one-outstanding-group B3 contract.
                    with lock:
                        try:bc.reserve(n+1)
                        except BudgetStop:return 0
                        bc.start(1);v=q.native(z);bc.complete()
                        bc.start(n,batch=True,perturbation=True);r=q.evaluate(pts,'original');bc.complete()
                        bc.end(True)
                else:
                    try:bc.take(n+1)
                    except Deny:return 0
                    v=dec.func(z,*ctx.a);r=pool.apply(list(pts));bc.complete(n+1)
                assert digest(np.r_[v,r])==gold
                return 1
            before=pool.snapshot(opt['args'])
            with ThreadPoolExecutor(max_workers=4) as t:answers=list(t.map(test,range(4)))
            delta=sum(a[2] for a in pool.snapshot())-sum(a[2] for a in before)
            assert sum(answers)==1 and delta==(0 if b3 else n)
            if b3:
                s=BudgetController.recover(bc.events);assert s['rejected_complete_fg']==3 and s['physical_scalar_evaluations']==n+1
            else:assert bc.done==n+1 and not bc.outstanding and bc.denied==3
            runs.append(dict(grants=answers,worker_rows=delta,ledger=bc.events if b3 else bc.log))
        return runs
    q=Kernel(ctx);gold=digest([q.native(a) for a in [z,*pts]])
    save(OUT/'concurrency.json',dict(reference=gold,workers=run(False),b3_with_owner_lock=run(True)))
    dec.get_coordinates=prev
pool=Ordered(3)
try:
    dec=core.SLICES(relax_model='none');results=[]
    for name in ('check/test1/0','admission/JVASP-68571','admission/JVASP-107626','admission/JVASP-47788'):
        x,opt=pickle.loads((RAW/name/'input.pkl').read_bytes())
        n=len(x);k=n+1;tag=name.split('/')[-1]
        if tag=='0':contention(pool,dec,x,opt)
        def frozen(mode,method,cap):
            d=OUT/tag/f'{cap}_{mode}_{method}';d.mkdir(parents=True)
            engine=extended.run_fit if mode.startswith('budget') else run_fit
            _,v,info,h=engine(dec.func,x,opt|dict(maxfun=cap if mode=='native' else 15000),dec,mode+'_'+method,SOLVER,tag,d,True,0)
            save(d/'record.json',h)
            return inspect(d,h)|dict(values=h['objectives_sha'])
        if tag=='0':
            for cap in [100,15000]:
                for method in ['serial','original']:
                    a=frozen('native',method,cap)
                    results.append(dict(tag=tag,protocol='native',cap=cap,method=method,**a))
                    print('native',tag,cap,method,a['rows'],a['task'])
        for cap in sorted(set([1,k-1,k,2*k-1,2*k,100]+([3000,15000] if tag=='0' else []))):
            mode='hard' if cap==15000 else 'cap' if cap==100 else 'edge' if cap==k else f'budget{cap}'
            methods={m:frozen(mode,m,cap) for m in ['original','serial']}
            methods['workers']=generic(x,opt,pool,cap,dec,OUT/tag/f'{cap}_workers')
            for m,a in methods.items():
                results.append(dict(tag=tag,protocol='hard',cap=cap,method=m,**a))
                assert a['rows']==k*a['fg']<=cap and not a['inflight'] and not a['reserve_left']
            dif={j:[a[j] for a in methods.values()] for j in ['rows','denied','x','task','nit','trace','values'] if len(set(str(a[j]) for a in methods.values()))>1}
            print(tag,cap,methods['original']['rows'],methods['original']['task'],dif)
            save(OUT/'all.json',results)
finally:pool.close()
