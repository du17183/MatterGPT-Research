import pandas as pd,numpy as np, json,sys,csv,hashlib
from pathlib import Path
def read(f):return json.loads(f.read_bytes())
def data():
 rows=[]
 for p in sorted(Path('raw/trial').glob('0*/receipt.json')):
  r=read(p)
  j={k:r[k] for k in 'id idx arm protocol rep seed band wall core_s'.split()}
  assert all(r[k]==v for k,v in plan[j['idx']].items())
  assert r['clean'] and r['gc']
  assert r['id']==roster[r['i']]['id']
  h=r['stage2'];t=r['result'];ph=t.get('diagnostics',{}).get('phase_seconds',{})
  c=p.parent/'structures/0000.cif'
  if c.exists():assert hashlib.sha256(c.read_bytes()).hexdigest()==r['cif']
  hh=lambda x:hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest() if x else None
  j.update(status=t['status'],entered=len(h),inputhash=hh([v['signature'] for v in h]),fit=hh([{k:v[k] for k in 'states objective_sha x_end final_grad f_sha task warn nit physical fg denied'.split()} for v in h]),cif=r['cif'],nbf=hh(r['nbf']),topology=hh(r['output']),solver=sum(v['solver_s'] for v in h),rows=sum(v['physical'] for v in h),denied=sum(v['denied'] for v in h),gfn=ph.get('get_inner_p_target',0.),relax=sum(v for k,v in ph.items() if k.startswith('relax')),path=str(p),ring=r['ring']['ns']*1e-9,**r['ring'])
  if j['protocol']=='hard':assert all(v['physical']<=15000 for v in h)
  rows.append(j)
 v=pd.DataFrame(rows)
 assert len(v)==360 and v.idx.is_unique and not v.duplicated(['id','protocol','rep','arm']).any()
 ref=v[v.arm=='Ref'].set_index(['id','protocol','rep'])
 for k in 'status nbf topology inputhash fit cif'.split():
  v['match_'+k]=[int(pd.notna(r[k]) and r[k]==ref.loc[(r.id,r.protocol,r.rep),k]) for _,r in v.iterrows()]
 v.to_csv('raw/full.csv',index=False)
 return v
plan=read(Path('config/order.json'));roster=read(Path('config/roster.json'))
v=data()
cols=['idx','entered','calls','fallback','denied']+['match_'+k for k in 'status nbf topology inputhash fit cif'.split()]
z=v.groupby(['protocol','arm'])[cols].agg({k:'sum' if k!='idx' else 'size' for k in cols});z.to_csv('results/fidelity.csv');print(z.to_string())
print(v.status.value_counts(),v.loc[v.match_fit==0,'id'].unique(),v.loc[v.match_cif==0,'id'].unique())
metrics=['wall','core_s','gfn','ring','solver','relax','scanned','passes','rows']
med=v.groupby(['protocol','band','id','arm'])[metrics].median().reset_index()
med.to_csv('results/paired.csv',index=False)
g=med.groupby(['protocol','arm'])[metrics].sum();g.to_csv('results/time.csv')
print(g.round(6).to_string())
rng=np.random.default_rng(202612229)
out=[];each=[];omit=[]
for pr,group in med.groupby('protocol'):
 for test,ref in [('Join',a) for a in sorted(set(group.arm)-{'Join'})]+([('Index','Stop'),('Stop','Walk'),('One','Stop'),('Walk','Ref')] if pr=='native' else []):
  a=group[group.arm==test].set_index('id').sort_index();b=group[group.arm==ref].set_index('id').sort_index();assert a.index.equals(b.index)
  for m in ['wall','core_s','gfn','ring']:
   x=a[m].values;y=b[m].values
   for tag in ['all','S','M','L']:
    f=np.where(a.band==tag)[0] if tag!='all' else np.arange(len(a))
    X=x[f];Y=y[f]
    if Y.sum()<=0:continue
    bins=a.band.values[f]
    ids=np.column_stack([rng.choice(np.flatnonzero(bins==u),size=(20000,np.sum(bins==u))) for u in np.unique(bins)])
    bt=Y[ids].sum(axis=1);sel=bt>0
    ci=np.quantile(1-X[ids].sum(axis=1)[sel]/bt[sel],[.025,.975])
    out.append(dict(protocol=pr,band=tag,test=test,ref=ref,metric=m,n=len(f),ref_s=Y.sum(),test_s=X.sum(),gain=1-X.sum()/Y.sum(),low=ci[0],high=ci[1],faster=int((X<Y).sum()),n_boot=sel.sum()))
   if m=='wall':
    for i,k in enumerate(a.index):omit.append(dict(protocol=pr,test=test,ref=ref,omit=k,gain=1-(x.sum()-x[i])/(y.sum()-y[i])))
   for rep,g0 in v.query('protocol==@pr').groupby('rep'):
    tx=g0.loc[g0.arm==test,m].sum();ty=g0.loc[g0.arm==ref,m].sum()
    each.append(dict(protocol=pr,rep=rep,test=test,ref=ref,metric=m,test_s=tx,ref_s=ty,gain=1-tx/ty if ty else None))
effects=pd.DataFrame(out);effects.to_csv('results/effects.csv',index=False)
pd.DataFrame(each).to_csv('results/rounds.csv',index=False)
pd.DataFrame(omit).to_csv('results/omit.csv',index=False)
print(effects.query("band=='all' and metric in ['wall','ring']")[['protocol','test','ref','metric','gain','low','high','faster']].round(5).to_string(index=False))
u=pd.read_csv('raw/development.csv')
u.groupby(['id','arm'])[['ns','helper','raw','accepted','passes','scanned','skip_distance']].median().groupby('arm').sum().to_csv('results/dev.csv')
