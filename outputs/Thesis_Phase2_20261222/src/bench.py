"""Counterexample test, no decoding, no B3 reconstruction. Inputs are local trusted receipts."""
import sys,os,inspect,textwrap,csv,random,platform
from pathlib import Path
sys.path.insert(0,os.environ['W47']+'/src')
import runtime44
D0=Path(os.environ['D']);os.environ['SLICES_MODEL_CACHE']=str(D0/'build/nequip')
from variants47 import *
from objective_budget_validated import points
from threadpoolctl import threadpool_info
from matched47 import reduce_np
import scipy
T0=Path(os.environ['T']);S0=Path(os.environ['B'])
refs=read(F/'raw/serial/summary.json')
keys='physical fg denied states objective_sha x_end final_grad f_sha task warn nit'.split()
def cases():
    cases=[]
    for i,row in enumerate(CASES):
        n=row['id']; f=F/'raw/admission'/n/'input.pkl'
        assert refs[i]['id']==n
        cases.append(('W84',n,row['band'],f,F/'raw/serial'/n,refs[i],row['identity']))
    bands={r['id']:r['band'] for r in csv.DictReader(open(S0/'results/new_raw.csv'))}
    for n in sorted(bands):
        f=S0/'raw/trial'/(n+'.pkl');folder=S0/'raw/serial'/n
        ref=dict(native=read(folder/'d01.json')|dict(denied=0),hard=read(folder/'strict.json'))
        sig=read(next((S0/'raw/trial').glob('*_'+n+'/receipt.json')))['stage2'][0]['signature']
        cases.append(('S12',n,bands[n],f,folder,ref,sig))
    assert len(cases)==len(set(r[1] for r in cases))==96
    return cases
def get(case):
    p,n,b,f,folder,refs0,sig=case
    x,opt=pickle.loads(f.read_bytes());s=inputsign(x,opt)
    assert all(sig[k]==v for k,v in s.items()),n
    meta=dict(panel=p,id=n,band=b,d=s['d'],edges=s['e'],nodes=s['n'],terms=s['m'],pairs=s['pairs'])
    return x,opt,meta
def factory(fn,sq,tw,sm=False):
    src=textwrap.dedent(inspect.getsource(fn))
    for on,a,b in [(sq,'(gram-c.targ)**2','np.float_power(gram-c.targ,2.)'),
          (tw,'(c.bsig/np.sqrt(np.maximum(gram[:,c.diag],1e-10)))**12','np.float_power(c.bsig/np.sqrt(np.maximum(gram[:,c.diag],1e-10)),12.)'),
          (tw,'(c.sig/v)**12','np.float_power(c.sig/v,12.)'),
          (sm,'np.add.accumulate(np.column_stack((np.zeros(m),terms,extra)),axis=1)[:,-1]','np.sum(np.column_stack((terms,extra)),axis=1)')]:
        if on:
            assert src.count(a)==1
            src=src.replace(a,b)
    loc={};exec(compile(src,'<isolated library comparison>','exec'),fn.__globals__,loc)
    return loc[fn.__name__]
fbatch=factory(Kernel.batch,1,1)
fnp=factory(reduce_np,1,1)
reductions=dict(N=reduce_np,only2=factory(reduce_np,1,0),only12=factory(reduce_np,0,1),F=fnp,sumF=factory(reduce_np,1,1,True),K=reduce_c)
def runmethod(code):
    class Alt(MapExact):
        def evaluate(self,pts,tag):
            if code=='K':return Kernel.batch(self,pts,'ordered_c')
            if code=='N':return Kernel.batch(self,pts,'numpy')
            if code=='F':return fbatch(self,pts,'numpy')
            gram,r=geometry(self.c,pts,'Y')
            return (reduce_c if code=='KY' else fnp)(self,gram,r)
    return bind(solve47,scipynative=bind(scipynative,MapExact=Alt),map_exact=bind(generic,D01=Alt))
def record(f,row):
    if f.tell()==0:csv.DictWriter(f,row.keys()).writeheader()
    csv.DictWriter(f,row.keys()).writerow(row)
def diff(x,y):return np.asarray(x).view('u8')!=np.asarray(y).view('u8')
def fixed(cases0,dec):
    with open('raw/fixed.csv','w') as file,open('raw/failures.csv','w') as mis:
        for case in cases0:
            x,opt,meta=get(case);n=len(x);q=MapExact(opt,dec)
            with np.load(case[4]/'native.npz') as t:
                xx=t['x'];vals=t['objectives'].reshape(-1,n+1);grad=t['g']
            lo,hi=np.array(opt['bounds']).T
            stats={a:Counter() for a in reductions};gmax=Counter();fmax=Counter()
            for j,z in enumerate(xx):
                step=steps(z,lo,hi,opt['epsilon']);dx=step-z
                pts=points(z,step,np.arange(n));gram,r=geometry(q.c,pts,'B')
                answers={k:fn(q,gram,r) for k,fn in reductions.items()}
                if j==0:
                    for a,fn,pol in [('K',Kernel.batch,'ordered_c'),('F',fbatch,'numpy'),('N',Kernel.batch,'numpy')]:
                        assert not diff(answers[a],fn(q,pts,pol)).any()
                base=vals[j,0];truth=vals[j,1:]
                assert not diff((truth-base)/dx,grad[j]).any()
                for a,y in answers.items():
                    g=(y-base)/dx;bad=diff(y,truth);gbad=diff(g,grad[j])
                    assert np.isfinite(g).all()
                    stats[a].update(bad_f=int(bad.sum()),bad_g=int(gbad.sum()),bad_grad=int(gbad.any()))
                    gmax[a]=max(gmax[a],float(np.max(abs(g-grad[j]))));fmax[a]=max(fmax[a],float(np.max(abs(y-truth))))
                wrong=np.stack([diff(answers[k],truth) for k in ('N','F','only2','only12','K')]).any(0)
                for k in np.where(wrong)[0]:
                    record(mis,meta|dict(point=j,coordinate=int(k),step=dx[k],ref=truth[k].hex(),ref_grad=grad[j,k])|{a:y[k].hex() for a,y in answers.items()})
            for a,counts in stats.items():
                record(file,meta|dict(arm=a,fg=len(xx),perturb=len(xx)*n,**counts,max_df=fmax[a],max_dg=gmax[a]))
            file.flush()
def timed(cases0,dec):
    arms={a:runmethod(a) for a in ('N','K','F','FY','KY')}
    rng=random.Random(221247)
    x,opt,meta=get(cases0[0])
    for pr in ('native','hard'):
        for a,fn in arms.items():fn('T',pr,dec,x,opt,None,None,D0/'build/work','warm')
    with open('raw/solver.csv','w') as file:
        for rep in range(3):
            seq=cases0.copy();rng.shuffle(seq)
            for ix,case in enumerate(seq):
                x,opt,meta=get(case)
                prs=['native','hard'];rng.shuffle(prs)
                for pr in prs:
                    names=list(arms);rng.shuffle(names);ref=case[5][pr]
                    for pos,a in enumerate(names):
                        t=clock();u=process_time()
                        _,h=arms[a]('T',pr,dec,x,opt,None,None,D0/'build/work',case[1])
                        cpu=process_time()-u;wall=clock()-t
                        same={k:h[k]==ref[k] for k in keys}
                        assert pr!='hard' or h['physical']<=15000
                        record(file,meta|dict(protocol=pr,rep=rep,order=ix,pos=pos,arm=a,wall_s=wall,core_s=cpu,exact=int(all(same.values())),differ='|'.join(k for k in keys if not same[k]))|{k:h[k] for k in keys})
                    file.flush()
                if ix%16==0:print(rep,ix,flush=True)
if __name__=='__main__':
    dec=core.SLICES(relax_model='none')
    print(sys.version,platform.platform(),scipy.__version__,np.__version__,os.sched_getaffinity(0),threadpool_info(),flush=True)
    assert all(v['num_threads']==1 for v in threadpool_info() if v['user_api']=='blas')
    rows=cases()
    if sys.argv[1]=='time':timed(rows,dec)
    if sys.argv[1]=='fixed':fixed(rows,dec)

