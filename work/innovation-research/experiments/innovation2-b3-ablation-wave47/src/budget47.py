"""Diagnostic two-by-two accounting and cap study. No modifications to P401 or P407."""
from variants47 import *
from serial46 import extended
from P403_Budget_Controller import BudgetStop
import random
class Compact:
    """A counter-only successful-run control. It cannot recover interrupted requests."""
    def __init__(self,capacity=None,journal=None):
        assert journal is None
        self.capacity=capacity;self.used=0;self.reserved=0;self.dispatch=0
        self.denied=0;self.batches=0;self.failed=0;self.events=self
    def emit(self,*a,**kw):pass
    def reserve(self,n):
        assert not self.reserved and not self.dispatch
        if self.capacity is not None and self.used+n>self.capacity:
            self.denied+=1
            raise BudgetStop
        self.reserved=n
    def start(self,n,*,batch=False,**kw):
        assert not self.dispatch and 0<n<=self.reserved
        self.used+=n;self.reserved-=n;self.dispatch=n;self.batches+=int(batch)
    def complete(self,failed=0,**kw):
        assert self.dispatch>0
        self.failed+=failed;self.dispatch=0
    def end(self,complete=False):
        assert complete and not self.dispatch and not self.reserved
def compact_counts(c):
    assert not c.failed and not c.reserved and not c.dispatch
    return dict(physical_scalar_evaluations=c.used,batch_invocations=c.batches,failed_evaluations=c.failed,rejected_complete_fg=c.denied,unused_reservation_to_release=0)
def other_driver():
    return bind(run_fit,BudgetController=Compact,replay=compact_counts)
def summary(h,y):
    return dict(states=h['trace_sha'],objective_sha=h['objectives_sha'],x_end=h['x_end_sha'],final_grad=h['gradient_sha'],f_sha=digest(y) if y is not None else None,
        physical=h['physical_scalar_evaluations'],fg=h['batch_invocations'],denied=h['rejected_complete_fg'],task=h['task'],warn=h['warnflag'],nit=h['nit'])
def call(driver,mode,dec,x,opt,cache,path):
    t=clock();u=process_time()
    with cache.lease():
        z,y,info,h=cache.use('B',driver)(dec.func,x,opt,dec,mode+'_original',SOLVER,path.name,path,False,0)
    cpu=process_time()-u;elapsed=clock()-t
    q=summary(h,y)
    assert q['physical']==q['fg']*(len(x)+1)
    return q,elapsed,cpu
def controlled(lane,dec,cache,out,ids):
    light=other_driver()
    ref=read(F/'raw/serial/summary.json')
    rng=random.Random(470521+ord(lane))
    for rep in range(3):
        rng.shuffle(ids)
        for i in ids:
            name=CASES[i]['id']
            x,opt=pickle.loads((F/'raw/admission'/name/'input.pkl').read_bytes())
            assert all(v==CASES[i]['identity'][k] for k,v in inputsign(x,opt).items())
            arms=[('full','native'),('full','hard'),('lite','native'),('lite','hard')]
            rng.shuffle(arms);items=[]
            for arm,pr in arms:
                q,wall,cpu=call(run_fit if arm=='full' else light,pr,dec,x,opt,cache,out)
                rr=ref[i][pr]
                eq=all(q[k]==rr[k] for k in q)
                assert eq,(name,pr,arm,[(k,q[k],rr[k]) for k in q if q[k]!=rr[k]])
                items.append(dict(i=i,id=name,band=CASES[i]['band'],arm=arm,protocol=pr,rep=rep,wall_s=wall,core_s=cpu,match=eq,**q))
            save(out/f'time_{rep}_{i}.json',items)
            print('accounting',rep,name,flush=True)
def edge_compare(dec,cache,out,ids,pool):
    ref=read(F/'raw/serial/summary.json')
    for i in ids:
        name=CASES[i]['id'];x,opt=pickle.loads((F/'raw/admission'/name/'input.pkl').read_bytes())
        d=len(x);q=d+1
        rows=[]
        for level,cap in [('pre',d),('one',q),('under_two',2*q-1),('two',2*q),('mid',max(1,ref[i]['native']['fg']//2)*q+d//2)]:
            # "native" is a diagnostic of standard soft maxfun termination at a nominal limit.
            dest=out/name/level;dest.mkdir(parents=True)
            soft,_,_=call(run_fit,'native',dec,x,opt|dict(maxfun=cap),cache,dest)
            hard,_,_=call(extended.run_fit,'budget'+str(cap),dec,x,opt,cache,dest)
            rows.append(dict(i=i,id=name,d=d,level=level,cap=cap,arm='soft',**soft))
            rows.append(dict(i=i,id=name,d=d,level=level,cap=cap,arm='B',**hard))
            for a in ('W','T','N'):
                before=pool.snapshot() if a=='W' else []
                z,y,info,r=(map_exact if a=='T' else generic)(x,opt,pool,cap,dec,dest,'A1' if a=='W' else 'A2')
                if a=='W':
                    after=pool.snapshot()
                    assert sum(e[2] for e in after)-sum(e[2] for e in before)==d*r['fg']
                v=dict(states=r['trace'],objective_sha=r['values'],x_end=digest(z),final_grad=digest(info['grad']),f_sha=digest(y) if y is not None else None,
                       physical=r['rows'],fg=r['fg'],denied=r['denied'],task=str(info['task']),warn=int(info['warnflag']),nit=int(info['nit']))
                rows.append(dict(i=i,id=name,d=d,level=level,cap=cap,arm=a,**v))
                assert v['physical']==q*v['fg']<=cap
            assert hard['physical']<=cap
            assert all(r['physical']%(r['d']+1)==0 for r in rows)
        save(out/f'boundary_{i}.json',rows)
        print('boundary',name,flush=True)
if __name__=='__main__':
    lane=sys.argv[1];out=RAW/('cost-'+lane);out.mkdir()
    ids=sorted(set(x['i'] for x in read(CFG/'plan.json')[lane]))
    pool=Ordered(3);dec=core.SLICES(relax_model='none');cache=Shared()
    try:
        controlled(lane,dec,cache,out,ids)
        edge_compare(dec,cache,out,ids,pool)
    finally:pool.close()
