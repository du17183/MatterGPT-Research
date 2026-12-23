from pathlib import Path
import pandas as pd
rows=[]
for panel in ['dev','hold','gen']:
 d=pd.concat(pd.read_csv(f) for f in sorted(Path('raw').glob('times_'+panel+'_*.csv')))
 for arm,g in d.groupby('arm'):
  def value(col):
   return col.groupby(g.id).median().sum()/1e9
  tot=value(g.wall_ns)
  for label,s in [('heavy',g.heavy_ns),('all',g.charge_ns+g.heavy_ns)]:
   after=value(g.wall_ns-s)
   rows.append(dict(panel=panel,arm=arm,drop=label,original_s=tot,if_free_s=after,saved_s=tot-after,pct=100*(1-after/tot)))
x=pd.DataFrame(rows);x.to_csv('results/conditional_limits.csv',index=False);print(x.query('arm=="S"').to_string(index=False))
q=pd.read_csv('results/by_case.csv')
u=q.query('panel=="gen" and metric=="kernel_ns"').set_index('id')
ps=pd.read_csv('results/quotient_pairs.csv').query('increment')
print('four pairs larger of each S EEQ sec',sum(max(u.loc[t.left,'S'],u.loc[t.right,'S']) for t in ps.itertuples()))
print('n+3 bounds checked')
