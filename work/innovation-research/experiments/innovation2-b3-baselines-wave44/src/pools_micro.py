"""Persistent ordered scalar maps, with one broadcast of the frozen geometry per solve."""
from runtime44 import *
import multiprocessing as mp
from multiprocessing.pool import ThreadPool
import threading
from time import process_time
from scipy.optimize._numdiff import approx_derivative
tls=threading.local()
def init_pool(barrier):
    tls.barrier=barrier
    tls.calls=0
def prepare(args):
    if args is not None:
        tls.ctx=Context(args)
        tls.obj=core.SLICES(relax_model='none')
        tls.obj.get_coordinates=lambda a,*unused:tls.ctx.tree.lift(a)
    tls.barrier.wait(timeout=20)
    return os.getpid(),process_time(),tls.calls
def scalar_job(x):
    tls.calls+=1
    return tls.obj.func(x,*tls.ctx.a)
class Ordered:
    def __init__(self,n,kind='process'):
        t=clock()
        self.kind=kind;self.n=n;self.batches=0;self.rows=0
        ctx=mp.get_context('fork')
        self.pool=(ctx.Pool if kind=='process' else ThreadPool)(n,initializer=init_pool,initargs=(ctx.Barrier(n),))
        snap=self.snapshot()
        self.ids=sorted({s[0] for s in snap})
        self.startup=clock()-t
    def snapshot(self,args=None):
        return self.pool.map(prepare,[args]*self.n,chunksize=1)
    def apply(self,pts):
        part=(len(pts)+self.n-1)//self.n
        v=self.pool.map(scalar_job,pts,chunksize=part)
        self.batches+=1;self.rows+=len(v)
        return np.asarray(v,dtype=np.float64)
    def close(self):
        self.pool.close();self.pool.join()
def micro():
    data=[pickle.loads((RAW/'check/test1'/str(i)/'input.pkl').read_bytes()) for i in (0,1,3,4)]
    outcomes=[]
    for kind,n in [('process',2),('thread',2),('process',4),('thread',4),('process',3)]:
        p=Ordered(n,kind)
        vals=[]
        for x,opt in data:
            q=Kernel(Context(opt['args']))
            lo,hi=np.array(opt['bounds']).T
            x=np.clip(x,lo,hi)  # same projection as _minimize_lbfgsb
            t=clock();p.snapshot(opt['args']);prep=clock()-t
            def m(unused,it):return p.apply(list(it))[:,None]
            def calc(worker):
                return approx_derivative(q.native,x,method='2-point',abs_step=opt['epsilon'],bounds=(lo,hi),workers=worker)
            before=p.snapshot()
            ref=calc(1); got=calc(m)
            assert digest(ref)==digest(got)
            times=[]
            for _ in range(20):
                a=clock();got=calc(m);times.append(clock()-a)
                assert digest(got)==digest(ref)
            after=p.snapshot()
            assert sum(s[2] for s in after)-sum(s[2] for s in before)==21*len(x)
            vals.append(dict(d=len(x),median=float(np.median(times)),times=times,prepare=prep,exact=True))
        out=dict(kind=kind,n=n,setup=p.startup,measured=vals,geomean=float(np.exp(np.mean(np.log([v['median'] for v in vals])))))
        print(kind,n,out['geomean'],flush=True)
        outcomes.append(out);p.close()
    win=min((r for r in outcomes if r['kind']=='process'),key=lambda a:a['geomean'])
    save(CFG/'micro.json',dict(historical_ids=[read(RAW/'check/test1'/str(i)/'identity.json')['case'] for i in (0,1,3,4)],
          rule='Minimum geometric mean of per-case median among persistent processes. Thread runs diagnostic only.',winner=win['n'],rows=outcomes))
if __name__=='__main__':micro()
