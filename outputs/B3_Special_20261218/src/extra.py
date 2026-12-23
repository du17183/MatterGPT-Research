from pathlib import Path
import os,pandas as p,numpy as np,json,hashlib
r=Path("results");q=p.read_csv(r/'quality.csv')
assert len(q)==2160 and not q[['eform','gap']].isna().any().any()
assert q.groupby(['source','id','arm','protocol']).structure_hash.nunique().max()==1
q=q.drop_duplicates(['source','id','arm','protocol'])
q.groupby(['source','arm','protocol'])[['valid','eform_hit','gap_hit','joint']].sum().to_csv(r/'quality_summary.csv')
for k in ['W46','W47']:
 x=p.read_csv(r/(k+'_raw.csv'));x.groupby(['protocol','arm'])[['wall_s','core_s','worker_s','parent_s','solver_s','fg','physical','nit','denied','overshoot']].sum().to_csv(r/(k+'_times.csv'))
 if k=='W46':
  raw=x[x.arm=='A1'];z=x[x.arm=='A5']
  pieces=[]
  for group,v in raw.groupby(['protocol','id']):
   u=z[(z.protocol==group[0])&(z.id==group[1])]
   t=v.sort_values('core_s').iloc[1]
   pieces.append(dict(protocol=group[0],id=group[1],ordered_core=t.core_s,worker=t.worker_s,main_reaped=t.parent_s,b3=u.core_s.median(),net=t.core_s-u.core_s.median(),other=t.parent_s-u.core_s.median()))
  y=p.DataFrame(pieces);y.to_csv(r/'decomposition.csv',index=False);print(y.groupby('protocol').sum(numeric_only=True).round(4))
  print(x.query('arm=="A5"').lifetime_rss_KiB.max())
  assert set(x.id)==set(p.read_csv(r/'W47_raw.csv').id)
for k in ['new','W47']:
 x=p.read_csv(r/(k+'_raw.csv'))
 if k=='new':
  print(x.groupby('band').agg({'d':['min','max'],'n':['min','max']}))
  print('sums',x.groupby(['protocol','arm']).wall_s.sum())
  print('startup',json.loads(Path('raw/trial/startup.json').read_text())['objects'])
  print('largest',x.pivot_table(index=['protocol','id'],columns='arm',values='wall_s',aggfunc='median').assign(diff=lambda t:t['B']-t['T']).sort_values('diff').iloc[[-1,0]])
print('W47 FG diff')
t=p.read_csv('B3_04_Paired_Statistics.csv')
print(t.query('band=="all" and stage in ["fixed","matched"] and metric=="core_s"')[['stage','protocol','base','test','effect_pct','lo','hi']].round(3).to_string(index=False))
z=p.read_csv('raw/W43/p406-all-arms.csv')
print(z[z.arm.isin(['serial','original'])].groupby(['protocol','arm'])[['wall','physical_evals','stage2_seconds','hard_budget_stops']].sum())
for k in ['W44','W45']:
 z=p.read_csv(r/(k+'_raw.csv'))
 print(k,z.groupby('arm')[['peak_rss_parent_MiB','peak_rss_active_sum_MiB']].max().round(1))
print(t.query('stage=="new" and metric=="wall_s"')[['protocol','band','effect_pct','mean_pct','median_pct','min_drop1','max_drop1']].round(2).to_string(index=False))
print(p.read_csv('results/by_round.csv').query('stage=="new" and metric=="wall_s"').effect_pct.values)
