import pandas as pd,os,json,csv,ast
from pathlib import Path as P
import numpy as np
T=P(os.environ['T'])
def get(n):return pd.read_csv(T/'results'/n)
r=get('old_endpoints.csv')
r['arm']=r.id.str[:2];r['job']=r.id.str[3:]
print(pd.crosstab([r.arm,r.native,r.valid],r.geometry_status).to_string())
assert not (r.valid&~r.native).any()
r['stage']=np.select([r.valid,r.native],['valid','loss'],default='reject')
x=r.pivot(index='job',columns='arm',values='stage')
m=pd.crosstab(x.C0,x.C2);print(m);m.to_csv('results/flow.csv')
mix=pd.read_csv(T/'Thesis_04_C2_Reproduction.csv')
for layer in ['pools','selected']:
 z=[]
 for age in ['old','new']:
  u=get(age+'_'+layer+'.csv')
  u=u[u.target.isin(mix.target)]
  for arm,v in u.groupby('decode' if layer=='pools' else 'cell'):
   k=8 if layer=='pools' else 3
   z.append(dict(age=age,layer=layer,arm=arm,n=k*len(v),**{col:round(v[col].sum()*k) for col in ['valid','joint','gap_hit','eform_hit']},unique=v.e3_unique.sum(),dist=v.geometry.mean()))
  if layer=='selected':
   w=set(i for row in u.query("cell=='D'").selected_ids for i in ast.literal_eval(row))
   if age=='old':old=w
   else:print('D4 intersection',len(old&w))
 print(pd.DataFrame(z).round(5).to_string(index=False));pd.DataFrame(z).to_csv('results/paired_'+layer+'.csv',index=False)
o=json.load(open(T/'raw/test/generated.json'))
i=open('figure_data/example.txt').read().splitlines()[0]
j=next(r for r in o if i==r['record_id']);print(j['slices'],j['condition']);print(get('new_endpoints.csv').query('id==@i').iloc[:,8:14].to_string())

records=[]
for obs in json.loads((T/'raw/P116/data/test/effects.json').read_text())['all']:
 m=obs['metric']
 if m not in ('unique_conditional_geometry','eform_mae') or obs['layer']!='pool' or obs['contrast']!='C2−C0' or len(obs['seed_ids'])!=3:continue
 sub=get('old_pools.csv').pivot(index=['target','seed'],columns='decode',values=m).dropna()
 tt=sub.groupby('target').mean()
 assert len(sub)==obs['seed_target_pairs'] and len(tt)==obs['n']
 a,b=tt[['C0','C2']].mean()
 assert np.allclose([a,b-a],[obs['base'],obs['delta']],atol=1e-10,rtol=0)
 records.append(dict(field=m,targets=len(tt),pairs=len(sub),C0=a,C2=b,change=b-a,original_lo=obs['ci95'][0],original_hi=obs['ci95'][1]))
assert len(records)==2
print(records);pd.DataFrame(records).to_csv('results/conditional.csv',index=False)
