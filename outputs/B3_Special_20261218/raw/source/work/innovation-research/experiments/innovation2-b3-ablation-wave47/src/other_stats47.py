from stats47 import *
import sys
checkseal()
def getrows(pat):
    return [x for f in sorted(RAW.glob(pat)) for x in read(f)]
def lookup(data):
    t={(r['i'],r['arm'],r['rep']):r for r in data}
    assert len(t)==len(data)
    return t
def repeated(rows,armset):
    out={};t=lookup(rows)
    assert len(rows)==84*len(armset)*3
    for i,c in enumerate(cases):
        for a in armset:
            vals=[t[i,a,j] for j in range(3)]
            assert all(r['id']==c['id'] for r in vals)
            out[i,a]=dict(i=i,id=c['id'],band=c['band'],arm=a,**{k:np.median([r[k] for r in vals]) for k in ['wall_s','core_s']})
    return out
def aggregate(v,a,k='wall_s',ids=range(84)):
    return np.array([v[i,a][k] for i in ids])
def round_eff(rows,a,b):
    return {f'round{j+1}':1-sum(r['wall_s'] for r in rows if r['rep']==j and r['arm']==b)/sum(r['wall_s'] for r in rows if r['rep']==j and r['arm']==a) for j in range(3)}
def fg():
    rows=getrows('fixed-?/[012]_*.json')
    v=repeated(rows,arms);t=lookup(rows)
    table('fixed-times.csv',rows);table('fixed-medians.csv',list(v.values()))
    l=[]
    for a in arms:
        reps=[r for r in rows if r['rep']==0 and r['arm']==a]
        for r in reps:
            i=r['i'];n=r['fg'];path=RAW/('fixed-'+r['lane'])/f'{i}_{a}.npz'
            with np.load(path) as z,np.load(F/'raw/serial'/r['id']/'native.npz') as ref:
                assert z['g'].shape==ref['g'].shape
                g=(z['g'].view('u8')==ref['g'].view('u8')).all(1)
                f=(z['f'].view('u8')==ref['objectives'].reshape(n,-1).view('u8')).all(1)
                assert int((g&f).sum())==r['both_ok']
                for j in range(3):
                    q=t[i,a,j]
                    assert q['grad_sha']==hashlib.sha256(z['g'].tobytes()).hexdigest()
                    assert q['phys_sha']==hashlib.sha256(z['f'].tobytes()).hexdigest()
        l.append(dict(arm=a,wall_s=aggregate(v,a).sum(),core_s=aggregate(v,a,'core_s').sum(),**{k:sum(r[k] for r in reps) for k in ['fg','grad_ok','physical_ok','both_ok']},nexact=sum(r['both_ok']==r['fg'] for r in reps),max_abs=max(r['max_abs_g'] for r in reps)))
    e,y=evaluate(v,['wall_s','core_s'],'fixed')
    for u in e:u.update(round_eff(rows,u['base'],u['test']))
    table('fixed-totals.csv',l);table('fixed-interactions.csv',y);table('fixed-effects.csv',e)
    print('fixed replay',len(rows),l[0])
def budget():
    rows=getrows('cost-?/time_*.json')
    q=[r|dict(arm=r['arm']+'_'+r['protocol']) for r in rows]
    v=repeated(q,['full_native','full_hard','lite_native','lite_hard'])
    ref=read(F/'raw/serial/summary.json')
    assert all(r['match'] and all(r[k]==ref[r['i']][r['protocol']][k] for k in fields) for r in rows)
    table('budget-times.csv',rows);table('budget-medians.csv',list(v.values()))
    idx83=[i for i in range(84) if ref[i]['native']['physical']==ref[i]['hard']['physical']]
    assert len(idx83)==83
    idxex=np.setdiff1d(np.arange(84),idx83)[0]
    rng83=np.random.default_rng(470505)
    ix83=np.column_stack([rng83.choice([i for i in idx83 if cases[i]['band']==b],size=(50000,sum(cases[i]['band']==b for i in idx83))) for b in 'SML'])
    effects=[]
    for a,b in [('full_native','full_hard'),('lite_native','lite_hard'),('full_native','lite_native'),('full_hard','lite_hard')]:
        for k in ('wall_s','core_s'):
            x=aggregate(v,a,k);y=aggregate(v,b,k)
            effects.append(dict(base=a,test=b,field=k,**effect(x,y)))
            lo,hi=np.quantile(1-y[ix83].sum(1)/x[ix83].sum(1),[.025,.975])
            effects.append(dict(base=a,test=b,field=k,base_sum=x[idx83].sum(),test_sum=y[idx83].sum(),saving=(x-y)[idx83].sum(),effect=1-y[idx83].sum()/x[idx83].sum(),lo=lo,hi=hi,wins=int(sum(x[idx83]>y[idx83])),n=83))
    table('budget-effects.csv',effects)
    raw=getrows('edges-?/boundary_*.json')
    assert len(raw)==84*5*5
    test={(r['i'],r['level'],r['arm']):r for r in raw}
    for r in raw:
        ref=test[r['i'],r['level'],'B']
        assert r['physical']==r['fg']*(r['d']+1)
        r['over']=max(r['physical']-r['cap'],0)
        r['equal']=int(all(r[k]==ref[k] for k in fields))
        r['same_output']=int(all(r[k]==ref[k] for k in ['f_sha','x_end','final_grad']))
        r['same_physical']=int(r['physical']==ref['physical'])
        if r['arm']!='soft':assert r['over']==0
    table('boundary.csv',raw)
    totals=[]
    for a in ['soft','B','W','T','N']:
        g=[r for r in raw if r['arm']==a]
        uniq=list({(r['i'],r['cap']):r for r in g}.values())
        for level in ['all','distinct','pre','one','under_two','two','mid']:
            h=uniq if level=='distinct' else [r for r in g if level=='all' or r['level']==level]
            totals.append(dict(arm=a,level=level,n=len(h),over_n=sum(r['over']>0 for r in h),max_over=max(r['over'] for r in h),sum_over=sum(r['over'] for r in h),**{k:sum(r[k] for r in h) for k in ['equal','same_output','same_physical','denied','physical']}))
    table('boundary-totals.csv',totals)
    print('cost',len(rows),'edge',len(raw))
def catalogue():
    rows=getrows('prior/prior_*.json')
    arms2=['B','X','Y','Z','B16','P441']
    v=repeated(rows,arms2)
    table('prior-times.csv',rows);table('prior-medians.csv',list(v.values()))
    l=[]
    for a in arms2:
        group=[r for r in rows if r['arm']==a and r['rep']==0]
        l.append(dict(arm=a,wall_s=aggregate(v,a).sum(),core_s=aggregate(v,a,'core_s').sum(),fg=sum(r['fg'] for r in group),same=sum(r['same'] for r in group),nexact=sum(r['fg']==r['same'] for r in group)))
    table('prior-totals.csv',l)
    out=[]
    for a in ['B16','P441']:
        for b in ('B','X','Y','Z'):
            for k in ('wall_s','core_s'):
                out.append(dict(field=k,base=a,test=b,**effect(aggregate(v,a,k),aggregate(v,b,k)),**round_eff(rows,a,b)))
    table('prior-effects.csv',out)
    checks=read(RAW/'prior/checks.json');assert len(checks)==l[0]['fg']
    fields=[k for k in checks[0] if k.split('_')[0] in ('G','D','X','Y','Z')]
    tot=dict(n=len(checks),n_rows=sum(t['d'] for t in checks),n_unique=sum(t['distinct'] for t in checks),k1=sum(t['k']+1 for t in checks),eligible=sum(t['eligible'] for t in checks),distinct_k1=sum(t['distinct']==t['k']+1 for t in checks),matches={k:sum(t[k] for t in checks) for k in fields})
    put('intermediates.json',tot)
    print('earlier controls',len(rows),tot)
for part in sys.argv[1:] or ['fg','budget','catalogue']:{'fg':fg,'budget':budget,'catalogue':catalogue}[part]()
