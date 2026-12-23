"""W46 unblinding. Read every scheduled receipt, require all scheduled arms and compare archived arrays."""
from runtime44 import *
from reference65 import matcher,pair,THRESHOLD
from pymatgen.core import Structure
from functools import lru_cache
from collections import Counter
import csv
p=RAW/'stats';p.mkdir(exist_ok=True)
def table(name,rows):
    with (p/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def checks():
    seal=read(CFG/'seal46.json')
    for fl,h in seal['files'].items():assert sha((HOME/fl).read_bytes())==h
    for line in (CFG/'prereg.sha256').read_text().splitlines():assert sha((HOME/line[66:]).read_bytes())==line[:64]
    for lane in ('L','R'):
        boot=read(RAW/lane/'boot.json')
        assert all(q==seal['cores'][lane] for q in [boot['affinity']]+boot['worker_cores'])
        assert all(v['num_threads']==1 for v in boot['libs'])
        assert read(RAW/lane/'done.json')['n']==1008
checks()
cases=read(CFG/'locked-inputs.json')
order=read(CFG/'order.json')
protocols=('native','hard');arms=('A1','A2','A3','A5')
results={};paths={};rc=[];cif_path={}
keys=('states','objective_sha','x_end','final_grad','f_sha','nit','task','warn','physical','denied','fg')
def load_data():
    for lane in ('L','R'):
        jobs=order[lane];root=RAW/lane
        assert len(list(root.glob('*/receipt.json')))==len(jobs)==1008
        for j,b in enumerate(jobs):
            i,rep,protocol,a=(b[k] for k in ('i','rep','protocol','arm'))
            key=(protocol,i,rep,a);case=cases[i]
            folder=root/f"{j:04}_{protocol}_{a}_{case['id']}"
            r=read(folder/'receipt.json')
            assert all(r[k]==v for k,v in b.items()) and r['k']==j and r['lane']==lane
            assert case['id']==r['id'] and case['seed']==r['seed'] and key not in results
            q=r['result'];valid=len(r['stage2'])==1
            m=r['stage2'][0] if valid else {}
            path=folder/'structures/0000.cif'
            csha=sha(path.read_bytes()) if path.exists() else ''
            if q.get('cif_sha256'):assert csha==q['cif_sha256']
            if csha:cif_path[csha]=path
            checked=bool(valid and m['same_seal'] and q.get('input_sha256')==case['identity']['input_sha'] and
                 r['clean'] and r['gc_enabled'] and all(case['identity'][f]==v for f,v in m['signature'].items()))
            phys=m.get('physical',0);d=case['identity']['d']
            rows_ok=bool(valid and phys==m['fg']*(d+1) and (a!='A1' or r['worker_rows']==phys-m['fg']))
            if valid and a in ('A3','A5'):
                h=m['history']
                rows_ok=bool(rows_ok and h['physical_scalar_evaluations']==phys and not h['failed_evaluations'] and not h.get('uncertain_executed_rows') and not h['unused_reservation_to_release'] and h['trace_sha']==m['states'] and h['objectives_sha']==m['objective_sha'])
            if valid and protocol=='native':
                obs=read(folder/'optimizer.json')[0]
                records=[(tuple(t[0]),t[1],t[2],t[3],tuple(t[4]),tuple(t[5])) for t in obs]
                assert sha(''.join(map(repr,records)).encode())==m['states']
                with np.load(folder/'trace0.npz') as samples:
                    for src,k in [('objectives','objective_sha'),('g','gradient_sha'),('x','point_sha'),('x_end','x_end'),('g_end','final_grad')]:
                        assert digest(samples[src])==m[k]
                    assert len(samples['objectives'])==phys and len(samples['g'])==m['fg']
            diag=q.get('diagnostics') or {};ph=diag.get('phase_seconds') or {}
            entry=dict(protocol=protocol,i=i,id=r['id'],band=r['band'],rep=rep,arm=a,lane=lane,k=j,seed=r['seed'],status=r['status'],d=d,e=case['identity']['e'],
                wall_s=r['wall_s'],core_s=r['core_s'],parent_s=r['parent_s'],worker_s=r['worker_s'],worker_rows=r['worker_rows'],solver_s=m.get('solver_s',0),
                gc_s=m.get('gc_s',0),gc_slow=sum(x>.05 for x in m.get('gc_events',[])),gfn_s=ph.get('get_inner_p_target',0),
                relax_s=sum(x for k,x in ph.items() if k.startswith('relax')),load1=r['load'][0],physical=phys,nfev=m.get('nfev'),fg=m.get('fg'),nit=m.get('nit'),
                denied=m.get('denied'),overshoot=max(0,phys-15000),objective=m.get('objective'),task=m.get('task'),warn=m.get('warn'),
                states=m.get('states'),objective_sha=m.get('objective_sha'),x_end=m.get('x_end'),final_grad=m.get('final_grad'),f_sha=m.get('f_sha'),
                checked=int(checked),rows_ok=int(rows_ok),cif=csha,record=str(folder.relative_to(HOME)))
            results[key]=entry;rc.append(entry);paths[key]=folder
load_data()
assert len(results)==2016
table('requests.csv',rc)
ma=matcher()
@lru_cache(None)
def struct(h):return Structure.from_file(cif_path[h])
@lru_cache(None)
def compare_cif(l,r):
    if not l or not r:return 0,0
    s,asym=pair(ma,struct(l),struct(r))
    return int(s),int(asym)
pairs=[];native=[]
for pr in protocols:
    for i in range(84):
        for j in range(3):
            base=(pr,i,j,'A1');x=results[base]
            for a in ['A2','A3','A5']:
                key=(pr,i,j,a);y=results[key]
                assert x['lane']==y['lane']
                m,asym=compare_cif(x['cif'],y['cif'])
                row=dict(protocol=pr,i=i,id=x['id'],rep=j,arm=a,lane=x['lane'])
                row.update({k:int(x[k] is not None and y[k]==x[k]) for k in keys})
                row.update(status=int(y['status']==x['status']),cif=int(bool(x['cif']) and y['cif']==x['cif']),match=m,asym=asym,
                    endpoint_abs=abs(y['objective']-x['objective']) if x['objective'] is not None and y['objective'] is not None else None)
                row['exact']=int(all(row[k] for k in keys+('status','cif')) and x['checked'] and y['checked'])
                pairs.append(row)
                if pr=='native' and x['checked'] and y['checked']:
                    raw=dict(i=i,id=x['id'],rep=j,arm=a)
                    with np.load(paths[base]/'trace0.npz') as ref,np.load(paths[key]/'trace0.npz') as test:
                        for k in ['objectives','x','g','f','x_end','g_end']:
                            l,r=ref[k],test[k];same=l.shape==r.shape
                            raw[k]=int(same and l.dtype==r.dtype and l.tobytes()==r.tobytes())
                            raw[k+'_tol']=int(same and np.allclose(r,l,rtol=1e-7,atol=1e-9))
                    native.append(raw)
table('pairs.csv',pairs);table('native-raw.csv',native)
# Aggregate over the 84 cases, keeping repeats within composition.
stats={};mrows=[];erows=[];boots={l:read(RAW/l/'boot.json') for l in ('L','R')}
fields=('wall_s','core_s','solver_s','gc_s','gfn_s','relax_s','physical','fg','nit')
rng=np.random.default_rng(460509)
ix=np.column_stack([rng.integers(j,j+28,size=(50000,28),dtype=np.int32) for j in [0,28,56]])
def estimate(x,y,bid):
    xs=x[bid].sum(1);ys=y[bid].sum(1)
    lo,hi=np.quantile(1-ys/xs,[.025,.975])
    return float(lo),float(hi)
for pr in protocols:
    st={'arm':{},'comparison':{},'consistency':{},'pass':{}}
    rr=[r for r in rc if r['protocol']==pr]
    med={}
    for a in arms:
        g=[r for r in rr if r['arm']==a]
        assert len(g)==252
        seq={k:np.array([[results[pr,i,j,a][k] or 0. for j in range(3)] for i in range(84)]) for k in fields}
        med[a]={k:np.median(v,axis=1) for k,v in seq.items()}
        per=med[a]
        for i,c in enumerate(cases):
            mrows.append(dict(protocol=pr,i=i,id=c['id'],band=c['band'],arm=a,d=c['identity']['d'],edges=c['identity']['e'],**{k:v[i] for k,v in per.items()}))
        st['arm'][a]=dict(med_sum={k:v.sum() for k,v in per.items()},quartiles=np.quantile(per['wall_s'],[.25,.5,.75,.95]),
            reps=seq['wall_s'].sum(0),core_reps=seq['core_s'].sum(0),total={k:v.sum() for k,v in seq.items()},gc_slow=sum(r['gc_slow'] for r in g),
            overshoot_n=sum(r['overshoot']>0 for r in g),max_rows=max(r['physical'] for r in g),
            hit_ids=sorted({r['id'] for r in g if r['denied'] or r['overshoot']}),denials=sum(r['denied'] or 0 for r in g),
            states_stable=sum(len({results[pr,i,j,a]['states'] for j in range(3)})==1 for i in range(84)),
            bytes_stable=sum(len({results[pr,i,j,a]['cif'] for j in range(3)})==1 for i in range(84)),status=dict(Counter(r['status'] for r in g)),
            cases=sum(bool(r['cif']) for r in g),cv=np.median(seq['wall_s'].std(axis=1,ddof=1)/seq['wall_s'].mean(axis=1)),load=np.quantile([r['load1'] for r in g],[0,.5,1]))
        if a!='A1':
            group=[r for r in pairs if r['protocol']==pr and r['arm']==a]
            exact={k:sum(r[k] for r in group) for k in keys+('status','cif','match','asym','exact')}
            exact['differing']=sorted({r['id'] for r in group if not r['exact']})
            exact['maxf']=max((r['endpoint_abs'] for r in group if r['endpoint_abs'] is not None),default=None)
            exact['mismatch']=sorted({r['id'] for r in group if not r['match']})
            if pr=='native':
                u=[x for x in native if x['arm']==a]
                exact['vectors']={k:sum(x[k] for x in u) for k in list(native[0])[4:]}
            st['consistency'][a]=exact
    for a in arms[:3]:
        c={};st['comparison'][a]=c
        for k in ('wall_s','core_s','solver_s'):
            x=med[a][k];y=med['A5'][k]
            for part,slots in [('all',np.arange(84)),('S',np.arange(28)),('M',np.arange(28,56)),('L',np.arange(56,84))]:
                t=1-y[slots].sum()/x[slots].sum()
                l,h=estimate(x,y,ix if part=='all' else ix[:,slots])
                item=dict(protocol=pr,base=a,field=k,band=part,effect=t,lo=l,hi=h,base_sum=x[slots].sum(),reuse_sum=y[slots].sum(),
                        wins=int(sum(y[slots]<x[slots])),n=len(slots),median_pair=np.median(1-y[slots]/x[slots]))
                erows.append(item)
                if part=='all':c[k]=item
        v=st['arm'][a];u=st['arm']['A5']
        c['round_effects']=1-u['reps']/v['reps'];c['cpu_rounds']=1-u['core_reps']/v['core_reps']
        c['pooled']=1-u['total']['wall_s']/v['total']['wall_s']
        c['with_setup']=1-(u['total']['wall_s']+sum(x['objects'] for x in boots.values()))/(v['total']['wall_s']+(sum(x['pool'] for x in boots.values()) if a=='A1' else 0))
        c['lanes']={lane:1-sum(r['wall_s'] for r in rr if r['arm']=='A5' and r['lane']==lane)/sum(r['wall_s'] for r in rr if r['arm']==a and r['lane']==lane) for lane in ('L','R')}
        x=med[a]['wall_s'];y=med['A5']['wall_s'];loo=1-(y.sum()-y)/(x.sum()-x)
        c['loo']=[loo.min(),loo.max()];c['throughput']=x.sum()/y.sum()-1
    base=st['comparison']['A1']
    st['pass']=dict(wall=bool(base['wall_s']['effect']>=.05 and base['wall_s']['lo']>0),
        cpu=bool(base['core_s']['effect']>=.10 and base['core_s']['lo']>0),
        all_rounds=bool(min(base['round_effects'])>0),same=all(st['consistency'][a]['exact']==252 for a in ('A5','A3')),
        inputs_and_rows=all(r['checked'] and r['rows_ok'] for r in rr),
        hard_cap=pr!='hard' or all(r['physical']<=15000 for r in rr))
    if pr=='native':
        st['pass']['raw_arrays']=all(all(st['consistency'][a]['vectors'][k]==252 for k in ('objectives','x','g','f','x_end','g_end')) for a in ('A3','A5'))
    st['passed']=all(st['pass'].values())
    stats[pr]=st
    print(pr,st['pass'],base['wall_s'],base['core_s'],flush=True)
table('medians.csv',mrows);table('effects.csv',erows)
save(p/'summary.json',stats)
save(p/'gate.json',dict(passed=all(s['passed'] for s in stats.values()),per_protocol={pr:stats[pr]['pass'] for pr in protocols}))
