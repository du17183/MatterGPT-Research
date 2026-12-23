"""Run from the Phase 2 directory. Offline, uses only local csv for stats."""
import pandas as pd,numpy as np
from pathlib import Path
r=Path('results')
def save(f,x):
    if not isinstance(x,pd.DataFrame):x=pd.DataFrame(x)
    x.to_csv(r/f,index=False,float_format='%.10g')
def get(f):return pd.read_csv('raw/'+f+'.csv')
def eff(a,b):return 100*(1-a/b)
solver=get('solver');minimal=get('minimal')
fixed=get('fixed');bad=get('failures')
assert len(bad)==84 and (bad.only2==bad.ref).all() and (bad.only12==bad.N).all()
s=fixed.groupby(['panel','arm']).agg({'id':'nunique','fg':'sum','perturb':'sum','bad_f':'sum','bad_g':'sum','bad_grad':'sum','max_df':'max','max_dg':'max'}).reset_index()
save('fixed_identity.csv',s)
assert len(solver)==2880 and len(minimal)==2304
for x in [solver,minimal]:
    assert not x.duplicated(['id','protocol','rep','arm']).any()
    assert x[x.protocol=='hard'].physical.max()<=15000
    assert x.groupby(['id','protocol','arm']).exact.nunique().max()==1
    assert x[x.arm!='N'].exact.all()
    assert x[x.arm!='N'].groupby(['id','protocol'])[['states','objective_sha','final_grad','x_end','f_sha','nit','fg','physical','denied','task','warn']].nunique().max().max()==1
assert set(get('W47_raw').id)==set(get('W46_raw').id)==set(solver[solver.panel=='W84'].id)
assert set(get('new_raw').id)==set(solver[solver.panel=='S12'].id)
allstage=pd.concat([solver.assign(source='first'),minimal.assign(source='additional')])
save('solver_identity.csv',allstage.groupby(['source','panel','protocol','arm']).agg(runs=('id','size'),agree=('exact','sum'),ids=('id','nunique'),consistent=('exact',lambda x:x.sum()//3),cap_rejections=('denied','sum'),max_physical=('physical','max'),wall_total=('wall_s','sum')).reset_index())
results=[];per=[];rounds=[];ixcache={}
def matrix(labels):
    k=tuple(labels)
    if k not in ixcache:
        rng=np.random.default_rng(221203);w=[]
        for tag in sorted(set(k)):
            idx=np.flatnonzero(labels==tag)
            w.append(rng.choice(idx,(20000,len(idx))))
        ixcache[k]=np.hstack(w)
    return ixcache[k]
def run(x,source,panel,a,b,endpoints):
    if 'panel' in x:x=x[x.panel==panel]
    for prot,x0 in x[x.arm.isin([a,b])].groupby('protocol'):
        for endpoint in endpoints:
            key=dict(source=source,panel=panel,protocol=prot,control=a,treatment=b,metric=endpoint)
            pair=x0.pivot(index=['id','band','d','rep'],columns='arm',values=endpoint).reset_index()
            assert pair[[a,b]].notna().all().all() and len(pair)>0
            for rep,j in pair.groupby('rep'):
                rounds.append(key|dict(rep=rep,pct=eff(j[b].sum(),j[a].sum()),n=len(j)))
            by=pair.groupby(['id','band','d'])[[a,b]].median().reset_index()
            assert by.id.is_unique and len(by)==(84 if panel=='W84' else 12)
            for _,s in by.iterrows():
                per.append(key|dict(id=s.id,band=s.band,d=s.d,base=s[a],test=s[b],pct=eff(s[b],s[a])))
            for tag,y in [('all',by),*list(by.groupby('band'))]:
                u=y[a].to_numpy();v=y[b].to_numpy();ix=matrix(y.band.to_numpy())
                lo,hi=np.percentile(eff(v[ix].sum(1),u[ix].sum(1)),[2.5,97.5])
                results.append(key|dict(subset=tag,n=len(y),min_d=y.d.min(),max_d=y.d.max(),wins=(v<u).sum(),base=u.sum(),test=v.sum(),pct=eff(v.sum(),u.sum()),low=lo,high=hi,median=np.median(eff(v,u)),all_round_pct=eff(pair[b].sum(),pair[a].sum()) if tag=='all' else np.nan))
for p in ('W84','S12'):
    for a,b in [('N','K'),('F','K'),('FY','KY'),('N','F')]:run(solver,'solver',p,a,b,['wall_s','core_s'])
    for a,b in [('Q','K'),('QY','KY')]:run(minimal,'minimal',p,a,b,['wall_s','core_s'])
for stage,p,contrasts in [('W46','W84',[('A1','A5'),('A2','A5'),('A3','A5')]),('W47','W84',[(k,'B') for k in 'WNTGRY']),('new','S12',[('T','B')]),('fixed','W84',[('G','B'),('N','B'),('R','B')])]:
    x=get(stage+'_raw')
    for a,b in contrasts:run(x,stage,p,a,b,['wall_s','core_s']+(['solver_s'] if stage!='fixed' else []))
df=pd.DataFrame(results)
save('effects.csv',df);save('by_composition.csv',per);save('rounds.csv',rounds)
print(df[(df.subset=='all')&(df.metric=='wall_s')][['source','panel','protocol','control','treatment','wins','pct','low','high']].round(2).to_string(index=False))
# P351 paired receipts, N14 raw, no comparison across source panels.
jg=get('P351_Geometry_Comparison')
x=get('P351_Solver_Comparison')
assert len(x)==len(jg)==96
z=x.groupby('arm').agg(requests=('arm','size'),solver_s=('stage2_wall_s','sum'),actual_rows=('materialized_f_values','sum')).join(jg.groupby('arm').agg(endpoint=('actual_cif','sum'),same_end=('same_x_end','sum'),same_hash=('same_cif_sha','sum'),match=('symmetric_structure_match',lambda s:(s==True).sum())))
save('P351_audit.csv',z.reset_index())
xy=get('Raw_P96_Arms');xy=xy[xy.arm.isin(['b3','trf_jac'])]
rr=get('Paired_Requests');rr=rr[(rr.arm=='trf_jac')&(rr.control=='b3')]
pr=get('Proxy_Paired_Deltas');pr=pr[pr.arm=='trf_jac']
z=xy.pivot(index='case',columns='arm',values='wall_p96_s').loc[rr.case]
assert len(z)==87 and np.allclose(z.trf_jac,rr.s) and np.allclose(z.b3,rr.control_s)
assert len(pr)==73
rng=np.random.default_rng(4662026)
idx=rng.integers(0,len(z),(20000,len(z)))
lo,hi=np.quantile(eff(z.trf_jac.to_numpy()[idx].sum(-1),z.b3.to_numpy()[idx].sum(-1)),[.025,.975])
nm=dict(total=len(z),B=z.b3.sum(),trf=z.trf_jac.sum(),pct=eff(z.trf_jac.sum(),z.b3.sum()),lo=lo,hi=hi,raw_pct=eff(xy[xy.arm=='trf_jac'].raw_p96_s.sum(),xy[xy.arm=='b3'].raw_p96_s.sum()),fallback=rr.candidate_fallback.sum(),same=rr.match.eq(True).sum(),proxy=pr.property_guard.sum(),control_success=rr.control_success.sum(),candidate_success=rr.candidate_success.sum(),objective_violation=rr.obj_violation.eq(True).sum())
save('TRF_audit.csv',[nm]);print(nm)
save('TRF_pairs.csv',rr.merge(pr[['case','property_guard','gap_delta','eform_delta']],how='left',on='case',validate='one_to_one'))
budget=get('budget')
save('budgets.csv',budget.groupby('arm').agg(n=('arm','size'),excess=('excess',lambda s:(s>0).sum()),partial=('uncommitted_or_partial',lambda s:(s>0).sum())).reset_index())
# C2
x=get('c2_requests');x=x[x.panel=='P116'].copy()
x['diff']=x.C2-x.C0
assert len(x)==3072 and x.target.nunique()==128 and x.C2.sum()==2765 and x.C0.sum()==2130
assert x.groupby('target').size().eq(24).all()
save('C2_target.csv',x.groupby(['target','cell','n']).agg(proposals=('C0','size'),C0=('C0','sum'),C2=('C2','sum'),net=('diff','sum'),wins=('diff',lambda a:(a==1).sum()),losses=('diff',lambda a:(a==-1).sum())).reset_index())
for k in ['first','divtype','C2_terminal']:
    save('C2_'+k+'.csv',x.groupby(k).agg(proposals=('C0','size'),C0=('C0','sum'),C2=('C2','sum'),net=('diff','sum'),wins=('diff',lambda a:(a==1).sum()),losses=('diff',lambda a:(a==-1).sum())).reset_index())
c=[];checks=[];certs=get('gate_witnesses')
teach=get('teacher')
assert len(teach)==3072*8 and teach.exact.min()==teach.same_c0_div.min()==1
assert not teach.duplicated(['request','remove']).any()
stored=get('c2_counterfactual')
for panel in ('P116','Phase1'):
    u=stored[(stored.panel==panel)&stored.remove.isin(['id','stop','bound','tail','unmasked'])]
    cmp=u.merge(teach,on=['request','remove'],validate='one_to_one')
    assert len(cmp)==len(u)
    for k,j in cmp.groupby('remove'):
        checks.append(dict(panel=panel,remove=k,n=len(j),same_position=(j.position_x==j.position_y).sum(),same_token=(j.new_x.fillna('-')==j.new_y.fillna('-')).sum()))
save('C2_check_logits.csv',checks)
assert (teach[teach.remove=='C2'].set_index('request').C2.sort_index()==x.set_index('request').C2.sort_index()).all()
save('C2_action_types.csv',teach.groupby(['remove','reason']).agg(n=('C0','size'),valid=('C2','sum'),base=('C0','sum')).reset_index())
ids=teach.remove.isin(['id','stop','bound','tail','allbudget','static'])
zz=teach[ids].merge(certs[['request','remove','witness']],on=['request','remove'],how='left',validate='one_to_one')
assert (zz.witness.notna()==~zz.reason.isin(['identical','legal'])).all()
zz['alt_fixed']=zz.C2*zz.reason.eq('identical')
zz['alt_unknown']=zz.reason.eq('legal').astype(int)
zz['lo']=zz.C2-zz.alt_fixed-zz.alt_unknown;zz['hi']=zz.C2-zz.alt_fixed
save('C2_bounds_per_target.csv',zz.groupby(['remove','target']).agg(base=('C2','sum'),alt_fixed=('alt_fixed','sum'),unknown=('alt_unknown','sum'),lo=('lo','sum'),hi=('hi','sum')).reset_index())
for group in ['all','A','B',9301,9302,9303]:
    def pick(d):return d if group=='all' else d[d['seed' if type(group)==int else 'cell']==group]
    y=pick(x)
    a=y.groupby('target').mean(numeric_only=True).sort_index()
    n=len(a)
    w=np.random.default_rng(1152026).multinomial(n,np.repeat(1/n,n),size=20000)
    l,h=np.percentile(w@a['diff'].to_numpy()/n*100,[2.5,97.5])
    c.append(dict(group=group,remove='actual_vs_C0',n=len(y),targets=n,positive_targets=(a['diff']>0).sum(),negative_targets=(a['diff']<0).sum(),actual=y.C2.sum(),alt_min=y.C0.sum(),alt_max=y.C0.sum(),lo=y['diff'].sum(),hi=y['diff'].sum(),lower_pp=y['diff'].mean()*100,upper_pp=y['diff'].mean()*100,ci025=l,ci975=h))
    for k,v in pick(zz).groupby('remove'):
        c.append(dict(group=group,remove=k,n=len(v),targets=v.target.nunique(),actual=v.C2.sum(),unchanged=v.reason.eq('identical').sum(),forced_fail=v.witness.notna().sum(),unknown=v.alt_unknown.sum(),alt_min=v.alt_fixed.sum(),alt_max=v.alt_fixed.sum()+v.alt_unknown.sum(),lo=v.lo.sum(),hi=v.hi.sum(),lower_pp=100*v.lo.mean(),upper_pp=100*v.hi.mean()))
save('C2_effects.csv',c);print(pd.DataFrame(c).head(7).round(3).to_string(index=False))
print('PASS')

