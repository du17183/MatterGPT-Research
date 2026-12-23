"""Post hoc localization only. Same recorded D01 points; no optimizer and no reconstruction."""
from runtime44 import *
import strict44
from pools44 import Ordered
from scipy.optimize._numdiff import approx_derivative
from objective_budget_validated import points
import random,csv
from time import process_time
out=RAW/'fg-replay'
out.mkdir(exist_ok=False)
rng=random.Random(44203)
pool=Ordered(3); allrows=[]
try:
    rows=read(CFG/'locked-inputs.json')
    jobs=[]
    for i,row in enumerate(rows):
        f=next((RAW/'paired').glob('*_A0_'+row['id']+'/trace0.npz'))
        opt=pickle.loads((RAW/'admission'/row['id']/'input.pkl').read_bytes())[1]
        ctx=Context(opt['args'],opt)
        q=Kernel(ctx)
        data=dict(np.load(f))
        assert len(data['x'])*(ctx.d+1)==len(data['objectives'])
        jobs.append((q,opt,data,f))
    for rep in range(3):
        ids=list(range(12));rng.shuffle(ids)
        for i in ids:
            q,opt,v,f=jobs[i];q.begin();n=len(v['x'][0])
            lo,hi=np.array(opt['bounds']).T
            def calc(z,a):
                base=float(q.native(z))
                if a=='A3':
                    st=steps(z,lo,hi,opt['epsilon'])
                    y=q.evaluate(points(z,st,np.arange(n)),'original')
                    g=(y-base)/(st-z)
                else:
                    def map_func(func,it):
                        pts=list(it)
                        if a=='A1':return pool.apply(pts)[:,None]
                        return q.evaluate(np.asarray(pts),'numpy')[:,None]
                    g=approx_derivative(q.native,z,method='2-point',abs_step=opt['epsilon'],bounds=(lo,hi),f0=base,workers=1 if a=='A0' else map_func)
                return base,g
            pool.snapshot(opt['args'])
            arms=['A0','A1','A2','A3'];rng.shuffle(arms)
            for arm in arms:
                calc(v['x'][0],arm)
                before=pool.snapshot()
                cpu=process_time();t=clock()
                vals=[calc(z,arm) for z in v['x']]
                dt=clock()-t;ct=process_time()-cpu
                after=pool.snapshot()
                if arm=='A1':
                    assert sum(x[2] for x in after)-sum(x[2] for x in before)==len(vals)*n
                    ct+=sum(x[1] for x in after)-sum(x[1] for x in before)
                fv,gs=map(np.array,zip(*vals))
                assert digest(fv)==digest(v['f'])
                exact=(gs.view(np.uint64)==v['g'].view(np.uint64)).all(1)
                if arm!='A2':assert exact.all()
                allrows.append(dict(rep=rep,id=rows[i]['id'],index=i,band=rows[i]['band'],arm=arm,n=n,fg=len(fv),wall_s=dt,core_s=ct,grad_same=int(exact.sum()),
                      max_diff=np.max(abs(gs-v['g'])),sha=digest(gs),source=str(f.relative_to(HOME))))
                if rep==0:np.savez_compressed(out/f'{i}-{arm}.npz',g=gs,f=fv)
finally:pool.close()
with (out/'times.csv').open('w') as fh:
    w=csv.DictWriter(fh,fieldnames=allrows[0].keys());w.writeheader();w.writerows(allrows)
ix=np.column_stack([np.random.default_rng(44203+j).integers(j,j+4,(20000,4)) for j in (0,4,8)])
effects={}
for k in ('wall_s','core_s'):
    effect={}
    for a in ['A3','A0','A1','A2']:
        u=np.array([np.median([r[k] for r in allrows if r['arm']==a and r['index']==i]) for i in range(12)])
        if a=='A3':b=u
        s=1-b[ix].sum(1)/u[ix].sum(1)
        effect[a]=dict(seconds=u.sum(),count=sum(r['grad_same'] for r in allrows if r['rep']==0 and r['arm']==a),
               reduction=1-b.sum()/u.sum(),ci=np.quantile(s,[.025,.975]),wins=int((b<u).sum()))
    effects[k]=effect
save(out/'analysis.json',effects)
print(effects)
