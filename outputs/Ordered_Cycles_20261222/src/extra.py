from fingerprint import color
from pathlib import Path
import numpy as np, pandas as pd,json
rng=np.random.default_rng(236245)
p=pd.read_csv('config/panels.csv')
g=p[p.family.isin(['GFN','COIL-DEL','DD','NCI1'])].copy()
g['color']=[color(np.fromfile('data/g/'+u+'.bin',np.int32).reshape(-1,66)) for u in g.id]
previous={r['color'] for r in json.load(open('raw/old_colors.json'))}
g['same_prior']=g.color.isin(previous)
g['same_in_group']=g.duplicated(['family','color'])
g['fresh']=~(g.same_prior|g.same_in_group)
g.to_csv('results/structural.csv',index=False)
print(g.groupby('family')[['same_prior','same_in_group','fresh']].sum())
v=g.merge(pd.read_csv('raw/binding.csv'),on='id',validate='1:1');assert len(v)==len(g)
b=v.groupby('family')[['n','Reverse','NXBound','Join','Lazy','diff8','diff64','diff500','diff1073741824']].sum()
print(b.to_string());b.to_csv('results/binding.csv')
d=pd.read_csv('raw/supplement.csv')
d['us']=d.ns/d.batch/1000;d['init']=d.prep/d.batch/1000
s=d.groupby(['id','arm'])[['us','init']].median().reset_index()
w=pd.read_csv('results/pergraph.csv').query('K==500 and U==20')
out=[]
for tag,B in [('additional',s),('primary',w)]:
 for fam,m in g.groupby('family'):
  for fresh in [0,1]:
   z=m[m.fresh] if fresh else m
   z=z.set_index('id')
   t=B[B.id.isin(z.index)].pivot(index='id',columns='arm',values='us')
   c=t.dropna(axis=1)
   if not len(c):continue
   bands=z.loc[c.index,'band']
   pools=[np.where(bands.values==k)[0] for k in sorted(bands.unique())]
   sel=np.column_stack([rng.choice(l,(20000,len(l))) for l in pools])
   denom=c.drop(columns='Join');joint=c.Join.values
   for name in [*denom.columns,'Best']:
    cols=denom if name=='Best' else denom[[name]]
    boot=1-joint[sel].sum(axis=1)/cols.values[sel].sum(axis=1).min(axis=1)
    lo,hi=np.quantile(boot,[.025,.975]);ref=cols.sum().idxmin()
    out.append(dict(test=tag,family=fam,fresh=fresh,n=len(z),vs=name,chosen=ref,join_ms=sum(joint)/1000,ref_ms=c[ref].sum()/1000,gain=1-sum(joint)/c[ref].sum(),low=lo,high=hi,wins=(joint<c[ref]).sum()))
u=pd.DataFrame(out);u.to_csv('results/sensitivity.csv',index=False)
print(u.query("test=='additional' and (fresh==0 or family=='GFN') or test=='primary' and fresh and vs=='Best'").round(5).to_string(index=False))

