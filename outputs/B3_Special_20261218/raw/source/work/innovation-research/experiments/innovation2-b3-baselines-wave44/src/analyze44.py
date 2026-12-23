"""Independent re-read of the W44 sealed receipts. No generator, optimizer or relaxer launched."""
from runtime44 import *
import csv,math,collections
from reference65 import matcher,pair,THRESHOLD
from pymatgen.core import Structure
from scipy.stats import chi2,t
from scipy.special import ndtr,roots_legendre
from functools import lru_cache
out=RAW/'summary';out.mkdir(exist_ok=True)
seal=read(CFG/'sealed.json')
for name,h in seal['sources'].items():assert sha((HOME/name).read_bytes())==h
cases=read(CFG/'locked-inputs.json')
sched=read(CFG/'schedule.json')
arms=['A0','A1','A2','A3']
def write(name,rows):
    with (out/name).open('w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
def readall(path):
    result={}
    for f in sorted((RAW/path).glob('*/receipt.json')):
        r=read(f);i=r['index'];j=r['rep'];a=r['arm'];k=r['ordinal']
        if path=='paired':assert sched[k]==dict(index=i,rep=j,arm=a)
        assert r['id']==cases[i]['id'] and len(r['stage2'])==1
        p=r['stage2'][0];z=r['result']
        assert p['same_seal'] and z['input_sha256']==cases[i]['identity']['input_sha']
        cif=f.parent/'structures/0000.cif'
        assert sha(cif.read_bytes())==z['cif_sha256']
        with np.load(f.parent/'trace0.npz') as npz:v=dict(npz)
        assert len(v['objectives'])==p['physical'] and len(v['g'])==p['fg']
        for k1,k2 in zip(['objectives','g','x','x_end','g_end'],['objective_sha','gradient_sha','point_sha','x_end','final_grad']):
            assert digest(v[k1])==p[k2]
        assert (i,j,a) not in result
        result[i,j,a]=r,p,v,cif
    return result
ma=matcher()
def compare(base,target):
    r,p,u,c=base;s,q,v,d=target
    exact=lambda a,b:a.shape==b.shape and a.dtype==b.dtype and a.tobytes()==b.tobytes()
    near=lambda a,b:bool(a.shape==b.shape and np.allclose(b,a,rtol=1e-7,atol=1e-9))
    h={'id':r['id'],'rep':r['rep'],'arm':s['arm'],'base':r['arm']}
    for a in ['objectives','g','x','f','x_end','g_end']:
        h[a]=int(exact(u[a],v[a]));h[a+'_tol']=int(near(u[a],v[a]))
    m,asym=pair(ma,Structure.from_file(c),Structure.from_file(d))
    err=abs(q['objective']-p['objective'])
    h.update(states=int(p['states']==q['states']),stop=int((p['task'],p['warn'])==(q['task'],q['warn'])),
        equal_nit=int(p['nit']==q['nit']),equal_physical=int(p['physical']==q['physical']),end_exact=int(p['f_sha']==q['f_sha']),
        abs_error=err,rel_error=err/max(abs(p['objective']),1e-300),f_end_tol=int(near(np.asarray(p['objective']),np.asarray(q['objective']))),
        cif=int(c.read_bytes()==d.read_bytes()),match=int(m),asymmetric=int(asym),base_rows=p['physical'],test_rows=q['physical'])
    return h
allr=readall('paired')
assert len(allr)==144
detail=[];cons=[]
for (i,j,a),(r,p,v,c) in allr.items():
    diag=r['result']['diagnostics'];ph=diag['phase_seconds']
    row=dict(id=r['id'],index=i,band=r['band'],arm=a,rep=j,ordinal=r['ordinal'],status=r['status'],load1=r['load'][0])
    row.update({k:r[k] for k in ['wall_s','p96_s','core_s','cpu_parent_s','cpu_workers_s','cpu_reaped_s','worker_rows','peak_rss_parent_MiB','peak_rss_active_sum_MiB','memory_samples']})
    row.update({k:p[k] for k in ['solver_s','gc_s','grad_call_ms','grad_inclusive_ms','physical','fg','callbacks','batches','nfev','stop_count','nit','objective','warn','n']})
    row.update(matrix_s=diag['construct_s']+diag['solve_s'],gfn_s=ph['get_inner_p_target'],metric_s=ph['get_metric_tensor'],
         relax_s=sum(v for k,v in ph.items() if k.startswith('relax')),parse_s=diag['cif_parse_s'],fg_window_s=sum(v['elapsed_fg_ms'])/1000,
         nonoptimizer_s=r['wall_s']-p['solver_s'],grand_gc=sum(g>.05 for g in p['gc_events']))
    row['other_s']=row['nonoptimizer_s']-sum(row[k] for k in ['matrix_s','gfn_s','metric_s','relax_s','parse_s'])
    row.update(task=p['task'],cif=sha(c.read_bytes()),states=p['states'])
    detail.append(row)
    if a!='A0':cons.append(compare(allr[i,j,'A0'],allr[i,j,a]))
write('requests.csv',detail);write('pairs.csv',cons)
summary={'threshold':THRESHOLD,'checks':{},'profiles':{},'arm':{},'stability':{}}
for a in arms:
    for key in ['states','cif']:
        summary['stability'][a+'_'+key]=sum(len({r[key] for r in detail if r['arm']==a and r['index']==i})==1 for i in range(12))
    if a=='A0':continue
    group=[r for r in cons if r['arm']==a]
    good={k:sum(r[k] for r in group) for k in list(group[0])[4:] if k not in ('abs_error','rel_error','base_rows','test_rows')}
    good.update(max_abs=max(r['abs_error'] for r in group),max_rel=max(r['rel_error'] for r in group),differences=sorted({r['id'] for r in group if not r['states']}))
    summary['checks'][a]=good
fields=list(detail[0])[7:-3]
med=[]
for a in arms:
    p=[r for r in detail if r['arm']==a]
    for i in range(12):
        v=[r for r in p if r['index']==i]
        assert len(v)==3
        row=dict(index=i,id=cases[i]['id'],formula=''.join(k+(str(n) if n>1 else '') for k,n in cases[i]['formula']),band=cases[i]['band'],arm=a,
          edges=cases[i]['edges'],pairs=cases[i]['identity']['pairs'])
        row.update({f:float(np.median([r[f] for r in v])) for f in fields})
        row['cv']=np.std([r['wall_s'] for r in v],ddof=1)/row['wall_s'];row['cv_mean']=np.std([r['wall_s'] for r in v],ddof=1)/np.mean([r['wall_s'] for r in v])
        med.append(row)
    summary['profiles'][a]={k:sum(r[k] for r in p) for k in ['wall_s','physical','fg','nit','batches','callbacks','worker_rows','core_s','grand_gc']}
    summary['profiles'][a].update(maxrss=max(r['peak_rss_active_sum_MiB'] for r in p),parent=max(r['peak_rss_parent_MiB'] for r in p),
       load=np.percentile([r['load1'] for r in p],[0,50,100]),rounds=[sum(r['wall_s'] for r in p if r['rep']==k) for k in range(3)],
       status=dict(collections.Counter(r['task'] for r in p)))
write('medians.csv',med)
def arr(a,f):return np.array([r[f] for r in med if r['arm']==a])
for a in arms:
    summary['arm'][a]={}
    for k in fields+['cv_mean']:
        v=arr(a,k)
        summary['arm'][a][k]=dict(total=v.sum(),q=np.percentile(v,[5,25,50,75,95]),max=v.max())
rng=np.random.default_rng(seal['bootstrap_seed'])
boot=np.column_stack([rng.integers(i,i+4,(20000,4)) for i in (0,4,8)])
effects=[]
for band,idx in [('all',np.arange(12))]+[(b,np.arange(4*j,4*j+4)) for j,b in enumerate('SML')]:
    ix=boot[:,idx]
    for a in arms[:3]:
        for k in ['wall_s','p96_s','solver_s','core_s','peak_rss_active_sum_MiB','peak_rss_parent_MiB','grad_call_ms','grad_inclusive_ms','fg_window_s','nonoptimizer_s','relax_s','gfn_s']:
            y=arr('A3',k);x=arr(a,k)
            s=1-y[ix].sum(1)/x[ix].sum(1)
            lo,hi=np.percentile(s,[2.5,97.5])
            effects.append(dict(group=band,base=a,measure=k,A3_sum=y[idx].sum(),base_sum=x[idx].sum(),reduction=1-y[idx].sum()/x[idx].sum(),
                  lo=lo,hi=hi,wins=np.sum(y[idx]<x[idx]),n=len(idx),median_pair=np.median(1-y[idx]/x[idx])))
write('effects.csv',effects)
# Prospective sensitivity. Two-sided noncentral-t approximation, balanced 3 strata; three repeats per composition.
z,w=roots_legendre(240)
@lru_cache(None)
def crit_for_n(n):
    df=n-3
    return t.ppf(.975,df)*np.sqrt(chi2.ppf((z+1)/2,df)/df)
power={}
for a in arms[:3]:
    x=arr(a,'wall_s');d=x-arr('A3','wall_s')
    sd=np.sqrt(np.mean(np.var(d.reshape(3,4),axis=1,ddof=1)))
    def size(delta,sd):
        for n in range(6,10002,3):
            crit=crit_for_n(n);theta=abs(delta)*np.sqrt(n)/sd
            if np.dot(w/2,ndtr(theta-crit)+ndtr(-theta-crit))>=.8:return n
    power[a]=dict(sigma=sd,unstratified_sd=d.std(ddof=1),delta=d.mean(),ref_mean=x.mean(),
       observed_sign_n=size(d.mean(),sd),hypothetical={str(g):[size(g*x.mean(),s) for s in (sd,d.std(ddof=1))] for g in [.03,.05,.10]})
summary['power']=power
save(out/'stats.json',summary)
bridge=[];bs={}
for b in ['strict','bridge']:
    for e in ['Eorig','E0','E1']:
        name=b+'-'+e
        br=readall(name);bs[name]=br
        for i in [0,4,8]:
            bridge.append(dict(stack=name,ref=name,**compare(br[i,0,'A0'],br[i,0,'A3'])))
            if e!='Eorig':
                ref=b+('-E0' if e=='E1' else '-Eorig')
                for a in ['A0','A3']:
                    bridge.append(dict(stack=name,ref=ref,**compare(bs[ref][i,0,a],br[i,0,a])))
write('bridge.csv',bridge)
past={}
f=EXPS/'N14_deep_4090/confirmation/Paired_Requests.csv'
data=list(csv.DictReader(f.open()))
for a,b in [('trf_jac','b3'),('deep_D','b3'),('deep_D','trf_jac')]:
    rr=[r for r in data if r['arm']==a and r['control']==b]
    assert len(rr)==87
    u,v=[sum(float(r[k]) for r in rr) for k in ['s','control_s']]
    past[a+'-'+b]=dict(n=len(rr),sec=u,ref_sec=v,reduction=1-u/v,matched=sum(r['match']=='True' for r in rr),
      paired=sum(r['candidate_success']==r['control_success']=='True' for r in rr),fallback=sum(r['candidate_fallback']=='True' for r in rr))
f2=next(ARCH.glob('P348_*/P351_*/P351_Paired_Effects.csv'))
for r in csv.DictReader(f2.open()):
    if r['candidate']=='B6' and r['group']=='all' and r['endpoint']=='wall_s':
        r['calc']=1-float(r['total_candidate_s'])/float(r['total_control_s'])
        past['P351_'+r['control']]=r
past.update(hashes={str(f):sha(f.read_bytes()),str(f2):sha(f2.read_bytes())})
save(out/'history.json',past)
budget=read(RAW/'budget/all.json')
triples=collections.defaultdict(list)
for r in budget:
    if r['protocol']=='hard':triples[r['tag'],r['cap']].append(r)
for (ident,c),rows in triples.items():
    assert len(rows)==3
    for k in ['denied','rows','nit','task','x','trace','values']:
        assert len({str(r[k]) for r in rows})==1,(ident,c,k)
    assert all(r['rows']<=c and not r['reserve_left'] and not r['inflight'] for r in rows)
write('budget.csv',[{k:r[k] for k in ['tag','n','protocol','method','cap','nfev','calls','rows','fg','batches','denied','inflight','reserve_left','nit','task','trace','values']} for r in budget])
print('OK',len(detail),len(cons),len(bridge),len(triples))
