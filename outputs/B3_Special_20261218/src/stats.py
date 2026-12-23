import pandas as pd, numpy as np,json,hashlib,os
from pathlib import Path
R=Path('results')
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
W={i:Path(os.environ[f'W{i}']) for i in range(44,48)}
df={};proof=[]
for i,w in W.items():
 tag='W'+str(i);folder=w/'raw'/('summary' if i<=45 else 'stats');x=pd.read_csv(folder/'requests.csv')
 if i<46:x['protocol']='native'
 if i==47:x['rep']=0
 audits=[];rss=[]
 for r in x.itertuples():
  f=w/(f'raw/paired/{r.ordinal:03}_{r.arm}_{r.id}' if i<46 else (r.record if i==46 else r.path))
  j=read(f/'receipt.json');a=j['stage2'][0]
  assert j['arm']==r.arm and j['id']==r.id and abs(j['wall_s']-r.wall_s)<1e-10 and abs(a['solver_s']-r.solver_s)<1e-10
  assert abs(r.core_s-(j['core_s'] if i>=46 else j['cpu_parent_s']+j['cpu_reaped_s']+j['cpu_workers_s']))<1e-9
  assert r.cif==sha(f/'structures/0000.cif')
  if i>=46:
   assert j['clean'] and r.states==a['states'] and r.physical==a['physical'] and j['protocol']==r.protocol and j['seed']==r.seed
   if r.protocol=='hard':assert r.physical<=15000
   assert abs(r.core_s-j['parent_s']-j['worker_s'])<1e-8
  rss.append(j.get('rss_kib',np.nan))
  audits.append([str(f.relative_to(w)),sha(f/'receipt.json'),r.cif])
 if i==46:x['lifetime_rss_KiB']=rss
 pd.DataFrame(audits,columns=['path','receipt_sha','cif_sha']).to_csv(R/f'{tag}_checks.csv',index=False)
 print(tag,len(x),x.arm.unique());df[tag]=x
 x.to_csv(R/f'{tag}_raw.csv',index=False)
refs=read(W[46]/'raw/serial/summary.json')
for tag,base in [('W46','A1'),('W47','W')]:
 x=df[tag];key=['id','protocol','rep'];z=x[x.arm==base].set_index(key)
 for r in x.itertuples():
  ref=refs[r.i][r.protocol];b=z.loc[(r.id,r.protocol,r.rep)]
  match={v:int(getattr(r,v)==ref[v]) for v in 'states objective_sha x_end final_grad f_sha physical nit warn task fg denied'.split()}
  proof.append(dict(stage=tag,protocol=r.protocol,arm=r.arm,id=r.id,rep=r.rep,solver=int(all(match.values())),**match,byte=int(b.cif==r.cif),structure_match=getattr(r,'structure_match',np.nan)))
p=pd.DataFrame(proof);p.to_csv(R/'historical_exact.csv',index=False)
p.drop(columns=['rep']).groupby(['stage','arm','protocol']).sum(numeric_only=True,min_count=1).to_csv(R/'historical_exact_summary.csv')
for name,pattern in [('fixed','fixed-?/[0-2]_*.json'),('matched','matched/[0-2]_*.json')]:
 v=[r for f in sorted((W[47]/'raw').glob(pattern)) for r in read(f)]
 z=pd.DataFrame(v)
 assert len(z)==(3024 if name=='fixed' else 2016)
 if name=='fixed':z['protocol']='fixed'
 else:z['band']=z.i.map(lambda i:'SML'[i//28])
 z.to_csv(R/(name+'_raw.csv'),index=False);df[name]=z
rss=pd.read_csv('raw/rss.csv');v=[]
for f in sorted(Path('raw/trial').glob('*/receipt.json')):
 j=read(f);z=j['stage2'][0];c=j['parts'];obs=rss[(rss.t>=j['begin'])&(rss.t<j['end'])]
 assert z['fg']==c['point_calls']==c['batch_calls'] and j['result']['status']=='UNIQUE_CIF'
 phase=z['signature'];y={k:j[k] for k in ['id','protocol','arm','band','rep','wall_s','core_s','parent_s','child_s','idx']}
 y.update({k:z[k] for k in ['physical','solver_s','fg','nit','task','denied','warn','states','objective_sha']})
 y.update(c);y.update(n=phase['n'],d=phase['d'],e=phase['e'],cif=sha(f.parent/'structures/0000.cif'),samples=len(obs),peak_MiB=obs.tree_KiB.max()/1024,parent_peak_MiB=obs.parent_KiB.max()/1024,objective_s=c['point_s']+c['batch_s'],fg_ms=1000*z['solver_s']/z['fg'],objective_ms=1000*(c['point_s']+c['batch_s'])/z['fg'])
 v.append(y)
z=pd.DataFrame(v);assert len(z)==144 and z.samples.min()>0
z.to_csv(R/'new_raw.csv',index=False);df['new']=z
z.groupby(['protocol','arm']).agg({k:'sum' for k in ['wall_s','core_s','parent_s','child_s','solver_s','solver_core_s','objective_s','physical','fg','nit','denied','get_inner_p_target_core_s','relax_core_s']}|{'peak_MiB':'max','fg_ms':'median','objective_ms':'median'}).to_csv(R/'new_total.csv')
comp={'W44':[('A0','A3'),('A1','A3')],'W45':[('A1','A5'),('A3','A5')],'W46':[('A1','A5'),('A3','A5'),('A2','A5')],'W47':[('W','B'),('G','B'),('GR','R'),('T','B'),('N','B'),('R','B'),('W','Y'),('Y','Z'),('B','Y'),('M','B'),('W','T'),('W','G')],'fixed':[('G','B'),('W','B'),('T','B'),('R','B'),('Y','Z')],'matched':[('TC','BC'),('TN','BN'),('BN','BC')],'new':[('T','B')]}
stats=[];pairs=[];rounds=[];indices={}
def estimate(a,b,bands):
 key=tuple(bands)
 if key not in indices:
  rng=np.random.default_rng(470505)
  indices[key]=np.column_stack([rng.choice(np.where(bands==h)[0],(50000,(bands==h).sum())) for h in sorted(set(bands))])
 idx=indices[key];fx=lambda a,b:100*(1-b/a)
 ci=np.percentile(fx(a[idx].sum(1),b[idx].sum(1)),[2.5,97.5])
 leave=fx(a.sum()-a,b.sum()-b)
 return dict(n=len(a),base_total=a.sum(),test_total=b.sum(),base_mean=a.mean(),test_mean=b.mean(),base_median=np.median(a),test_median=np.median(b),effect_pct=fx(a.sum(),b.sum()),lo=ci[0],hi=ci[1],mean_pct=fx(a,b).mean(),median_pct=np.median(fx(a,b)),wins=(b<a).sum(),min_drop1=leave.min(),max_drop1=leave.max())
for stage,x in df.items():
 for pr,z in x.groupby('protocol'):
  for a,b in comp[stage]:
   for field in ['wall_s','core_s','solver_s','solver_core_s','objective_s','fg_ms','peak_MiB']:
    if field not in z:continue
    y=z[z.arm.isin([a,b])].pivot(index=['band','id','rep'],columns='arm',values=field)[[a,b]].dropna()
    y=y.groupby(level=[0,1]).median().sort_index()
    labels=dict(stage=stage,protocol=pr,base=a,test=b,metric=field)
    for (band,ident),v in y.iterrows():pairs.append(labels|dict(id=ident,band=band,before=v[a],after=v[b],delta=v[a]-v[b],pct=100*(1-v[b]/v[a])))
    for band in ['all','S','M','L']:
     sub=y if band=='all' else y[y.index.get_level_values(0)==band]
     stats.append(labels|dict(band=band,**estimate(sub[a].values,sub[b].values,sub.index.get_level_values(0).values)))
    m=z[z.arm.isin([a,b])].groupby(['rep','arm'])[field].sum().unstack()
    for i,q in m.iterrows():rounds.append(labels|dict(rep=i,base_total=q[a],test_total=q[b],effect_pct=100*(1-q[b]/q[a])))
s=pd.DataFrame(stats)
s.to_csv('B3_04_Paired_Statistics.csv',index=False,float_format='%.9f')
pd.DataFrame(pairs).to_csv(R/'per_composition.csv',index=False)
pd.DataFrame(rounds).to_csv(R/'by_round.csv',index=False)
print(s[(s.band=='all')&(s.stage=='new')][['protocol','metric','base_total','test_total','effect_pct','lo','hi','wins']].round(3).to_string(index=False))
