"""Independent re-read of the W45 sealed receipts. No generator, optimizer or relaxer launched."""
from runtime44 import *
import csv,math,collections
from reference65 import matcher,pair,THRESHOLD
from pymatgen.core import Structure



out=RAW/'summary';out.mkdir(exist_ok=True)
seal=read(CFG/'sealed.json')
for name,h in seal['sources'].items():assert sha((HOME/name).read_bytes())==h
cases=read(CFG/'locked-inputs.json')
sched=read(CFG/'schedule.json')
arms=['A1','A2','A3','A5']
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
        assert p['clean'] and p['gc_on'] and p['same_seal'] and z['input_sha256']==cases[i]['identity']['input_sha']
        cif=f.parent/'structures/0000.cif'
        assert sha(cif.read_bytes())==z['cif_sha256']
        observed=read(f.parent/'optimizer.json')[0]
        converted=[(tuple(t[0]),t[1],t[2],t[3],tuple(t[4]),tuple(t[5])) for t in observed]
        assert sha(''.join(map(repr,converted)).encode())==p['states']
        assert p['physical']==p['fg']*(p['n']+1)
        if a=='A1':assert r['worker_rows']==p['fg']*p['n']
        if a in ('A3','A5'):
            assert p['history']['trace_sha']==p['states'] and p['physical']==p['history']['physical_scalar_evaluations']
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
assert len(allr)==576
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
    row.update(nongc_s=p['solver_s']-p['gc_s'],task=p['task'],cif=sha(c.read_bytes()),states=p['states'])
    detail.append(row)
    if a!='A1':cons.append(compare(allr[i,j,'A1'],allr[i,j,a]))
write('requests.csv',detail);write('pairs.csv',cons)
summary={'threshold':THRESHOLD,'checks':{},'profiles':{},'arm':{},'stability':{}}
for a in arms:
    for key in ['states','cif']:
        summary['stability'][a+'_'+key]=sum(len({r[key] for r in detail if r['arm']==a and r['index']==i})==1 for i in range(48))
    if a=='A1':continue
    group=[r for r in cons if r['arm']==a]
    good={k:sum(r[k] for r in group) for k in list(group[0])[4:] if k not in ('abs_error','rel_error','base_rows','test_rows')}
    good.update(max_abs=max(r['abs_error'] for r in group),max_rel=max(r['rel_error'] for r in group),differences=sorted({r['id'] for r in group if not r['states']}))
    summary['checks'][a]=good
fields=list(detail[0])[7:-3]
med=[]
for a in arms:
    p=[r for r in detail if r['arm']==a]
    for i in range(48):
        v=[r for r in p if r['index']==i]
        assert len(v)==3
        row=dict(index=i,id=cases[i]['id'],formula=''.join(k+(str(n) if n>1 else '') for k,n in cases[i]['formula']),band=cases[i]['band'],arm=a,
          edges=cases[i]['edges'],pairs=cases[i]['identity']['pairs'])
        row.update({f:float(np.median([r[f] for r in v])) for f in fields})
        row['cv']=np.std([r['wall_s'] for r in v],ddof=1)/row['wall_s'];row['cv_mean']=np.std([r['wall_s'] for r in v],ddof=1)/np.mean([r['wall_s'] for r in v])
        med.append(row)
    summary['profiles'][a]={k:sum(r[k] for r in p) for k in ['wall_s','physical','fg','nit','batches','callbacks','worker_rows','core_s','grand_gc','gc_s','solver_s','nonoptimizer_s','fg_window_s','gfn_s','relax_s']}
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
rng=np.random.default_rng(seal['bootstrap'])
boot=np.column_stack([rng.integers(i,i+16,(20000,16)) for i in (0,16,32)])
effects=[]
for band,idx in [('all',np.arange(48))]+[(b,np.arange(16*j,16*j+16)) for j,b in enumerate('SML')]:
    ix=boot[:,idx]
    for a in arms[:3]:
        for k in ['wall_s','p96_s','solver_s','core_s','peak_rss_active_sum_MiB','peak_rss_parent_MiB','grad_call_ms','grad_inclusive_ms','fg_window_s','nonoptimizer_s','relax_s','gfn_s']:
            y=arr('A5',k);x=arr(a,k)
            s=1-y[ix].sum(1)/x[ix].sum(1)
            lo,hi=np.percentile(s,[2.5,97.5])
            effects.append(dict(group=band,base=a,measure=k,A5_sum=y[idx].sum(),base_sum=x[idx].sum(),reduction=1-y[idx].sum()/x[idx].sum(),
                  lo=lo,hi=hi,wins=np.sum(y[idx]<x[idx]),n=len(idx),median_pair=np.median(1-y[idx]/x[idx])))
write('effects.csv',effects)
boots=read(RAW/'paired/boot.json')
summary['setup']=boots
sensitivity={};bycase=[]
for a in arms[:3]:
    x=arr(a,'wall_s');y=arr('A5','wall_s')
    once=boots['worker_startup'] if a=='A1' else 0
    delta=(x-y)
    without=1-(y.sum()-y)/(x.sum()-x)
    stages=arr(a,'solver_s')-arr('A5','solver_s')
    matched=np.array([all(allr[i,j,a][1]['states']==allr[i,j,'A5'][1]['states'] for j in range(3)) for i in range(48)])
    casesums=lambda subset:dict(n=int(subset.sum()),reduction=1-y[subset].sum()/x[subset].sum()) if subset.any() else None
    ratio=1-y[boot].sum(1)/x[boot].sum(1)
    sensitivity[a]=dict(startup_adjusted=1-(y.sum()+boots['resident_startup'])/(x.sum()+once),
        leave_out_range=[without.min(),without.max()],numerically_same=casesums(matched),other=casesums(~matched),
        repeats=[1-v/u for v,u in zip(summary['profiles']['A5']['rounds'],summary['profiles'][a]['rounds'])],
        total_difference=delta.sum(),stage_difference=stages.sum(),partition_extra=delta.sum()-stages.sum(),
        throughput=x.sum()/y.sum()-1,throughput_ci=np.quantile(1/(1-ratio)-1,[.025,.975]),win_all_3=sum(
           all(allr[i,j,a][0]['wall_s']>allr[i,j,'A5'][0]['wall_s'] for j in range(3)) for i in range(48)))
    for i in range(48):
        bycase.append(dict(id=cases[i]['id'],band=cases[i]['band'],base=a,ref_s=x[i],reuse_s=y[i],reduction=1-y[i]/x[i],
            same_trajectory=int(matched[i]),saving_s=delta[i],stage_saving_s=stages[i],leave_one_out=without[i]))
summary['sensitivity']=sensitivity
summary['occupancy']=read(RAW/'paired/completed.json')
summary['allstatus']=dict(collections.Counter(r['status'] for r in detail))
write('by-case.csv',bycase)
save(out/'stats.json',summary)
print('Complete',len(detail),len(cons),summary['allstatus'])
if (RAW/'budget/checks.json').exists():
    refs={r['id']:r for r in read(RAW/'budget/d01.json')}
    checked=[]
    for (i,j,a),(r,p,v,c) in allr.items():
        ref=refs[r['id']]
        checked.append(dict(id=r['id'],rep=j,arm=a,**{k:int(ref[k]==p[k]) for k in ('states','physical','task','warn','objective_sha','point_sha','gradient_sha','x_end','final_grad','f_sha','nit')}))
    write('serial.csv',checked)
    sc={a:sum(all(list(r.values())[3:]) for r in checked if r['arm']==a) for a in arms}
    bs=read(RAW/'budget/checks.json');raw=read(RAW/'budget/strict.json')
    assert all(v['rows']<=(v['cap']) and not v['reserve_left'] and not v['inflight'] and v['rows']==v['fg']*(v['n']+1) for v in raw)
    grouped={}
    for label,subset in [('all',bs),('new',[r for r in bs if r['id']!='p403']),('new-full',[r for r in bs if r['id']!='p403' and r['cap']==15000]),('p403',[r for r in bs if r['id']=='p403'])]:
        grouped[label]=dict(n=len(subset),events=sum(r['exact_events'] for r in subset),against_frozen=sum(not r['diff_frozen'] for r in subset),
           against_workers=sum(not r['diff_workers'] for r in subset),clean=sum(r['clean'] for r in subset),
           denied=sum(r['denied'] for r in subset),tasks=dict(collections.Counter(r['task'] for r in subset)),rows=sum(r['rows'] for r in subset))
    save(out/'guards.json',dict(serial=sc,budget=grouped,differences=[r for r in bs if r['diff_frozen'] or r['diff_workers'] or not r['exact_events']]))
    print(sc,grouped['all'])
if len(list((RAW/'isolated').glob('*/block.json')))==4:
    comp=[]
    for b in (0,1):
        records={a:read(RAW/'isolated'/f'{b}-{a}/block.json') for a in ['A1','A5']}
        for a,r in records.items():
            assert [t['index'] for t in r['rows']]==read(CFG/'block45.json')['blocks'][b]
            for t in r['rows']:
                i=t['index'];p=t['stage2'][0];q=allr[i,0,'A1']
                cif=RAW/'isolated'/f'{b}-{a}'/t['id']/'structures/0000.cif'
                assert sha(cif.read_bytes())==t['result']['cif_sha256']
                comp.append(dict(block=b,arm=a,id=t['id'],index=i,states=int(p['states']==q[1]['states']),
                    same_cif=int(cif.read_bytes()==q[3].read_bytes()),rows=p['physical'],gc_s=p['gc_s'],solver_s=p['solver_s'],
                    wall_s=t['wall_s'],cold_elapsed=t['cold_elapsed'],ready_s=r['ready_s'],from_launch=r['from_launch']))
    write('isolated.csv',comp)
    byarm={}
    for a in ('A1','A5'):
        z=[r for r in comp if r['arm']==a]
        byarm[a]=dict(cold=[next(r['from_launch'] for r in z if r['block']==b) for b in (0,1)],
             boot=[next(r['ready_s'] for r in z if r['block']==b) for b in (0,1)],
             warm=[sum(r['wall_s'] for r in z if r['block']==b) for b in (0,1)],states=sum(r['states'] for r in z),
             cif=sum(r['same_cif'] for r in z),gc=sum(r['gc_s'] for r in z))
    for k in ['cold','warm']:
        x,y=[np.array(byarm[a][k]) for a in ('A1','A5')]
        byarm[k]=dict(reduction=1-y.sum()/x.sum(),per_block=1-y/x)
    print('Independent sessions',byarm)
    save(out/'isolated.json',byarm)
