"""Supplement: control for earlier implementations, plus a separate untimed intermediate-value audit."""
from variants47 import *
from fg47 import sample,identical
from objective_budget_validated import points
import random
from pathlib import Path
sys.path[:0]=[str(next(ARCH.glob(tag+'_*'))/'src') for tag in ('P416','P438')]
from ordered_kernels import OrderedMetric
from execution438 import StrictMetric
def run():
    home=RAW/'prior';home.mkdir()
    cache=Shared()
    # Change only the constructor dependencies. Preserve inherited batch code.
    class Owned(Kernel):pass
    Owned.__init__=cache.init
    class Metric16(OrderedMetric,Owned):pass
    class Metric441(StrictMetric,Owned):pass
    armset=['B','X','Y','Z','B16','P441']
    rng=random.Random(470528)
    ids=list(range(84))
    for rep in range(3):
        rng.shuffle(ids)
        for i in ids:
            opt,values,c=sample(i);lo,hi=np.array(opt['bounds']).T
            u=values['x'];ix=np.arange(c.d);rng.shuffle(armset);data=[]
            for a in armset:
                with cache.lease():
                    q=Metric16(c,'numpy') if a=='B16' else Metric441(c,True) if a=='P441' else cache.byarm[a](c)
                    q.begin()
                    def calc(z):
                        f=float(q.native(z));st=steps(z,lo,hi,opt['epsilon'])
                        ys=q.evaluate(points(z,st,ix),'original')
                        return f,ys,(ys-f)/(st-z)
                    calc(u[0])
                    t=clock();p=process_time()
                    vals=[calc(z) for z in u]
                    cpu=process_time()-p;dt=clock()-t
                    base,y,gr=map(np.array,zip(*vals));f=np.column_stack((base,y))
                    same=identical(gr,values['g']) & identical(f,values['objectives'].reshape(len(u),c.d+1))
                    data.append(dict(i=i,rep=rep,arm=a,id=CASES[i]['id'],wall_s=dt,core_s=cpu,fg=len(u),same=int(same.sum()),sha=digest(gr),value_sha=digest(f)))
            save(home/f'prior_{rep}_{i}.json',data)
        print('prior',rep,len(ids),flush=True)
    checks=[]
    for i in range(84):
        opt,values,c=sample(i);lo,hi=np.array(opt['bounds']).T;ix=np.arange(c.d)
        for j,z in enumerate(values['x']):
            st=steps(z,lo,hi,opt['epsilon'])
            pts=points(z,st,ix)
            ms,p=materialize(c,pts,'B')
            gram,r=packed_geometry(c,ms,p)
            bits=pts[:,:c.k].view(np.uint64)
            unique=len({v.tobytes() for v in bits})
            t=dict(i=i,id=CASES[i]['id'],fg=j,d=int(c.d),k=int(c.k),distinct=unique,eligible=bool((bits[c.k:]==bits[c.k]).all()),gram_sha=digest(gram),distance_sha=digest(r))
            for a in ('G','D','X','Y','Z'):
                mt,pt=materialize(c,pts,a)
                q,dist=(scalar_geometry if a=='G' else packed_geometry)(c,mt,pt)
                for k,v,b in [('metric',mt,ms),('periodic',pt,p),('gram',q,gram),('distance',dist,r)]:
                    t[a+'_'+k]=v.shape==b.shape and v.tobytes()==b.tobytes()
            checks.append(t)
    save(home/'checks.json',checks)
    print('FG cases',len(checks),'distinct',sum(r['distinct'] for r in checks), 'rows',sum(r['d'] for r in checks))
if __name__=='__main__':run()
