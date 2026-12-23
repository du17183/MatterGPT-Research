from pathlib import Path
import re,json,hashlib
import numpy as np
import pandas as pd
def table(k):return pd.read_csv(k)
a=table('raw/roots.csv')
assert (a.fields==0).all() and (a.mismatch==0).all() and not a.fallback.any()
z=table('raw/blind_roots.csv')
assert (z.miss==0).all() and (z.gfn_equal==1).all() and not z.fallback.any()
y=table('raw/cases.csv');assert len(y)==30 and y.match.eq(1).all()
z.groupby('arm')[['n','miss','gfn_equal','raw','accepted','scanned','passes','cutoff20','cutoff500']].sum().to_csv('results/new_roots_summary.csv')
d=table('raw/transfer.csv')
m=pd.DataFrame(json.loads(Path('raw/generated.json').read_bytes()))
assert d.same.eq(1).all() and d.fallback.eq(0).all()
assert set(d.id)==set(m[m.status=='EXACT'].id) and d.groupby('id').checks.nunique().eq(1).all()
assert d.groupby('id').arm.nunique().eq(4).all() and len(d)==4*m.status.eq('EXACT').sum()
t=d.groupby(['group','arm'])[['seconds','ns','calls']].sum()
t.to_csv('results/transfer_timing.csv')
d['kernel']=d.ns*1e-9
rows=[];rng=np.random.default_rng(22582)
for k in ['all','a','b','c','d','e','f']:
 v=d if k=='all' else d[d.group==k]
 a=m if k=='all' else m[m.group==k]
 row=dict(group=k,targets=a.composition.nunique(),scheduled=len(a),probed=v.id.nunique(),eligible=v.composition.nunique())
 for metric in ['seconds','kernel']:
  mat=v.pivot_table(index='composition',columns='arm',values=metric,aggfunc='sum')
  for arm in ['Ref','Stop','Join','Index']:row[metric+'_'+arm]=mat[arm].sum()
  idx=rng.integers(0,len(mat),size=(20000,len(mat)))
  for arm in ['Ref','Stop','Index']:
   bs=1-mat.Join.values[idx].sum(axis=1)/mat[arm].values[idx].sum(axis=1)
   key=metric+'_gain_v_'+arm;row[key]=1-mat.Join.sum()/mat[arm].sum()
   row[key+'_lo'],row[key+'_hi']=np.quantile(bs,[.025,.975])
 rows.append(row)
v=pd.DataFrame(rows)
v.to_csv('results/transfer.csv',index=False);print(v.iloc[0].to_string())
print(v.loc[:,['group','probed','seconds_gain_v_Ref','seconds_gain_v_Stop','kernel_gain_v_Index']].round(4).to_string(index=False))
for tag in ['native','hard']:
 h=table('raw/full.csv').query('protocol==@tag')
 assert h.groupby(['id','rep']).status.nunique().eq(1).all()
 assert h.query('entered>0')[['match_fit','match_topology','match_cif','match_inputhash']].eq(1).all().all()
assert not table('raw/full.csv').fallback.any()
print('EVIDENCE_OK')
