"""Matched complete FG replay, including differences and base. No reconstruction, no optimizer."""
from variants47 import *
from objective_budget_validated import points
from scipy.optimize._numdiff import approx_derivative
import random,csv
def identical(arr,ref):
    a=np.array(arr,dtype=np.float64);b=np.array(ref,dtype=np.float64)
    assert a.shape==b.shape
    return (a.view(np.uint64)==b.view(np.uint64)).reshape(len(a),-1).all(1)
def sample(i):
    r=CASES[i];name=r['id']
    x,opt=pickle.loads((F/'raw/admission'/name/'input.pkl').read_bytes())
    assert all(v==r['identity'][k] for k,v in inputsign(x,opt).items())
    with np.load(F/'raw/serial'/name/'native.npz') as f:arr=dict(f)
    assert len(arr['x'])*(len(x)+1)==len(arr['objectives'])
    return opt,arr,Context(opt['args'],opt)
def main(lane):
    out=RAW/('fixed-'+lane);out.mkdir()
    pool=Ordered(3);s=Shared()
    try:
        assert all(x['num_threads']==1 for x in threadpool_info())
        rng=random.Random(470510+ord(lane))
        ids=sorted(set(x['i'] for x in read(CFG/'plan.json')[lane]))
        assert len(ids)==42
        save(out/'boot.json',dict(cores=sorted(os.sched_getaffinity(0)),workers=[sorted(os.sched_getaffinity(pid)) for pid in pool.ids],libs=threadpool_info()))
        for rep in range(3):
            rng.shuffle(ids)
            for i in ids:
                opt,v,c=sample(i);n=c.d;lo,hi=np.array(opt['bounds']).T
                xs=v['x'];pool.snapshot(opt['args'])
                arms=ALL.copy();rng.shuffle(arms);ix=np.arange(n)
                records=[]
                for a in arms:
                    with s.lease():
                        q=s.byarm.get(a,s.kernel)(c);q.begin()
                        def calc(z):
                            base=float(q.native(z))
                            if a in ('W','N','T'):
                                def map_func(unused,it):
                                    nonlocal yy
                                    pts=list(it)
                                    yy=pool.apply(pts) if a=='W' else q.batch(np.asarray(pts),'numpy' if a=='N' else 'ordered_c')
                                    return yy[:,None]
                                yy=None
                                g=approx_derivative(q.native,z,method='2-point',abs_step=opt['epsilon'],bounds=(lo,hi),f0=base,workers=map_func)
                            else:
                                st=steps(z,lo,hi,opt['epsilon']);pts=points(z,st,ix)
                                yy=q.evaluate(pts,'original')
                                g=(yy-base)/(st-z)
                            return base,yy,g
                        calc(xs[0])
                        before=pool.snapshot() if a=='W' else []
                        t=clock();u=process_time()
                        vals=[calc(z) for z in xs]
                        cpu=process_time()-u;elapsed=clock()-t
                        if a=='W':
                            after=pool.snapshot()
                            assert sum(x[2] for x in after)-sum(x[2] for x in before)==len(xs)*n
                            cpu+=sum(x[1] for x in after)-sum(x[1] for x in before)
                        base,y,g=map(np.array,zip(*vals))
                        f=np.column_stack((base,y))
                        okg=identical(g,v['g']);okf=identical(f,v['objectives'].reshape(len(xs),n+1))
                        assert identical(base,v['f']).all()
                        if rep==0:np.savez_compressed(out/f"{i}_{a}.npz",f=f,g=g)
                        records.append(dict(i=i,id=CASES[i]['id'],rep=rep,lane=lane,arm=a,d=n,k=int(c.k),band=CASES[i]['band'],wall_s=elapsed,core_s=cpu,fg=len(xs),base_ok=len(xs),grad_ok=int(okg.sum()),physical_ok=int(okf.sum()),both_ok=int((okg&okf).sum()),max_abs_g=float(abs(g-v['g']).max()),grad_sha=digest(g),phys_sha=digest(f)))
                    assert s.clean()
                save(out/f'{rep}_{i}.json',records)
                print(rep,i,len(xs),flush=True)
    finally:pool.close()
if __name__=='__main__':main(sys.argv[1])
