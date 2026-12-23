"""Independent, untimed Stage 2 audit on the sealed initializations; no P96 timers here."""
from driver46 import *
import gzip,importlib.util
from P403_Budget_Controller import BudgetController
spec=importlib.util.spec_from_file_location('p407_budget',next(ARCH.glob('P407_*/src/objective_budget.py')))
extended=importlib.util.module_from_spec(spec);spec.loader.exec_module(extended)
def audit(events,n,cap):
    # Recount rows independently of the summary and cross-check the original recovery logic.
    used=reserved=flight=groups=denied=0
    for e in events:
        kind=e['event'];v=e['n']
        if kind=='reserved':
            assert v==n+1 and reserved==flight==0 and used+v<=cap
            reserved=v
        elif kind=='dispatch':
            assert flight==0 and 0<v<=reserved
            reserved-=v;flight=v;used+=v
        elif kind=='completed':
            assert flight==v and not e['failed'] and not e['uncertain']
            flight=0
        elif kind=='commit':
            assert reserved==flight==0
            groups+=1
        elif kind=='denied':
            assert reserved==flight==0 and v==n+1 and used+v>cap
            denied+=1
        else:assert kind in ['fg','solver']
    assert used==groups*(n+1)<=cap and not reserved and not flight
    rec=BudgetController.recover(events)
    assert rec.get('physical_scalar_evaluations',0)==used and rec.get('rejected_complete_fg',0)==denied
    return dict(physical=used,denied=denied,fg=groups)
def frozen(dec,x,opt,a,out,cache,cap):
    d=out/f'{cap}-{a}';d.mkdir(exist_ok=False)
    driver=run_fit if cap==15000 else extended.run_fit
    method=('hard' if cap==15000 else 'budget'+str(cap))+('_serial' if a=='D01' else '_original')
    args=(dec.func,x,opt,dec,method,SOLVER,out.name,d,True,0)
    z,v,info,h=cache.fit(*args,original=driver) if a=='A5' else driver(*args)
    save(d/'receipt.json',h)
    trace=json.load(gzip.open(d/'trace_0.json.gz'))
    q=audit(trace['budget'],len(x),cap)
    assert q['physical']==h['physical_scalar_evaluations'] and q['denied']==h['rejected_complete_fg']
    return q|dict(states=h['trace_sha'],objective_sha=h['objectives_sha'],x_end=h['x_end_sha'],final_grad=h['gradient_sha'],
          f_sha=digest(v) if v is not None else 'NA',task=h['task'],warn=h['warnflag'],nit=h['nit'],event_sha=sha(json.dumps(trace,sort_keys=True).encode()))
def main():
    rows=read(CFG/'locked-inputs.json');home=RAW/'serial';home.mkdir(exist_ok=False)
    dec=core.SLICES(relax_model='none');cache=Resident()
    summary=[];edges=[]
    for i,r in enumerate(rows):
        d=home/r['id'];d.mkdir()
        x,opt=pickle.loads((RAW/'admission'/r['id']/'input.pkl').read_bytes())
        assert all(r['identity'][k]==v for k,v in inputsign(x,opt).items())
        _,m,arr,states=solve(dec.func,x,opt,dec,'A0',None,d,r['id'])
        save(d/'d01.json',m);np.savez_compressed(d/'native.npz',**arr)
        save(d/'optimizer.json',states)
        h=frozen(dec,x,opt,'D01',d,cache,15000)
        q=frozen(dec,x,opt,'A5',d,cache,15000)
        summary.append(dict(i=i,id=r['id'],native=m|{'denied':0},hard=h,observed_hard=q))
        if i in [0,28,56] or h['denied']:
            n=len(x)
            for cap in (n,n+1,2*n+1,2*n+2):
                u=frozen(dec,x,opt,'A3',d,cache,cap);v=frozen(dec,x,opt,'A5',d,cache,cap)
                edges.append(dict(case=r['id'],n=n,cap=cap,same=u==v,**v))
        print(i,r['id'],m['physical'],h['physical'],h['denied'],q['states']==h['states'],flush=True)
    save(home/'summary.json',summary);save(home/'edges.json',edges)
if __name__=='__main__':main()
