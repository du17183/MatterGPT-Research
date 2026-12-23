"""Compact raw-data replication. On the archived workspace set EXTRACT=1 to regenerate the four input files."""
from pathlib import Path as P
import os
import pandas as pd
import numpy as np
if os.getenv('EXTRACT')=='1':
 t=P(os.environ['T'])
 a=pd.read_csv(P(os.environ['U'])/'data/test/selected_by_target_seed.csv')
 a[a.cell.isin(['C','D'])][['seed','target','cell','valid','unique_ratio','geometry','eform_hit','gap_hit','joint']].to_csv('evidence/d4blocks.csv',index=False)
 for k,arms in [('W46',['A1','A5']),('W47',['G','B','N','R','T']),('fixed',['G','B'])]:
  a=pd.read_csv(t/f'raw/{k}_raw.csv',float_precision='round_trip')
  fields='protocol band id arm rep wall_s core_s fg solver_s trajectory_match overshoot cif_exact'.split()
  a[a.arm.isin(arms)][[x for x in fields if x in a]].to_csv('evidence/'+k+'blocks.csv',index=False)
 (P('evidence')/'p406pairs.csv').write_bytes((t/'results/P406/p406_per_case.csv').read_bytes())
def read(x):return pd.read_csv('evidence/'+x+'.csv',float_precision='round_trip')
d=read('d4blocks')
assert len(d)==768
p=np.random.default_rng(1152026).multinomial(128,[1/128]*128,20000)
for k in ['geometry','unique_ratio','valid','eform_hit','gap_hit','joint']:
 x=d.groupby(['target','cell'])[k].mean().unstack()
 assert x.shape==(128,2) and not x.isna().any().any()
 v=x.D-x.C
 s=p@v.to_numpy()/128
 print(k,x.mean().tolist(),v.mean(),v.mean()/x.C.mean(),np.quantile(s,[.025,.975]),np.quantile(s,.05/8))
raw=read('B3_Final_Experiment_Table')
results=[]
def report(scope,prot,base,metric,a,b,i):
 ci=np.percentile(100*(1-b[i].sum(1)/a[i].sum(1)),[2.5,97.5])
 m=[a.sum(),b.sum(),100*(1-b.sum()/a.sum()),*ci]
 y=raw[(raw.实验==scope)&(raw.协议==prot)&(raw.对照==base)&(raw.指标==metric)]
 assert len(y)==1
 r=y.iloc[0]
 delta=max(abs(np.array(m)-np.array([r.参照量,r.试验量,r.降幅百分比,r.下限95,r.上限95],dtype=float)))
 print(scope,prot,base,metric,np.round(m,6),'max delta',delta)
 results.append([scope,prot,base,metric,len(a),*m,delta])
for pr,g in read('p406pairs').groupby('protocol'):
 print(pr,g.groupby('status').size().to_dict(),g.trajectory_exact.sum(),g.cif_bytes_exact.sum())
 i=np.random.default_rng(401406).integers(len(g),size=(20000,len(g)))
 report('P406',pr,'D01','end_s',g.serial_seconds.to_numpy(),g.b3_seconds.to_numpy(),i)
for scope,refs,test in [('W46',['A1'],'A5'),('W47',['G','T'],'B'),('fixed',['G'],'B')]:
 for pr,g in read(scope+'blocks').groupby('protocol'):
  if scope=='W47':print('trajectory',pr,g.groupby('arm').trajectory_match.sum().to_dict())
  if scope=='fixed':print('fixed groups',g[g.arm=='B'].groupby('rep').fg.sum().to_dict())
  for ref in refs:
   for field in ['wall_s','core_s']+(['solver_s'] if scope=='W47' else []):
    a=g.pivot(index=['band','id','rep'],columns='arm',values=field)[[ref,test]].groupby(level=[0,1]).median().sort_index()
    bands=a.index.get_level_values(0).to_numpy()
    rng=np.random.default_rng(470505)
    idx=np.column_stack([rng.choice(np.where(bands==h)[0],(50000,(bands==h).sum())) for h in sorted(set(bands))])
    report(scope,pr,ref,field,a[ref].to_numpy(),a[test].to_numpy(),idx)
pd.DataFrame(results,columns='study protocol control metric n t0 t1 effect lo hi max_delta'.split()).to_csv('results/support_intervals.csv',index=False)
assert max(r[-1] for r in results)<1e-6
print('PASS')
