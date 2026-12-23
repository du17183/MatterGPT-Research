import pandas as pd, numpy as np,json
from pathlib import Path
p=pd.read_csv('config/panels.csv')
d=pd.concat([pd.read_csv(f'raw/timing{i}.csv') for i in range(4)],ignore_index=True)
m=pd.concat([pd.read_csv(f'raw/count{i}.csv') for i in range(4)],ignore_index=True)
q=['id','K','U'];key=q+['arm']
assert set(p.id)==set(d.id)==set(m.id)
assert len(p)==215 and len(d)==len(p)*7*8*7 and len(m)==len(d)//7
assert m.groupby(q).sha.nunique().eq(1).all() and m.groupby(q).classes.nunique().eq(1).all()
assert m.groupby(key).size().eq(1).all() and d.groupby(key).rep.nunique().eq(7).all()
assert d.groupby(q+['rep']).agg({'rank':'nunique','worker':'nunique'}).eq({'rank':8,'worker':1}).all().all()
assert d.ns.gt(d.prep).all() and d.batch.ge(1).all()
d['us']=d.ns/d.batch/1000
d['build_us']=d.prep/d.batch/1000
a=d.groupby(key,as_index=False)[['us','build_us']].median().merge(m,on=key,validate='1:1').merge(p.drop(columns='sha'),on='id')
a.to_csv('results/pergraph.csv',index=False)
off=pd.read_csv('raw/official.csv')
m0=a.query("K==500 and U==20 and arm=='Join'")
o=m0[['id','family','sha','n']].merge(off,on='id')
assert len(o)==366 and o.bad.eq(0).all() and o.sha.eq(o.hash).all() and o.n.eq(o.roots).all()
assert set(o.family)=={'GFN','NCI1','COIL-DEL','DD'}
assert m.legacy.sum()==39*8
o.groupby(['family','arm'])[['roots','bad','bad_fields']].sum().to_csv('results/official.csv')
print('N graphs, roots, cases, timed batches, sweeps',len(p),p.n.sum(),len(m),len(d),d.batch.sum())
print('direct comparisons',int((a.n*11*a.U).sum()))
rng=np.random.default_rng(1548122)
real=['GFN','COIL-DEL','DD','NCI1'];peers=['Plain','Stop','One','Index','Dist','BS','Lazy']
rows=[];per=[];rounds=[];summary=[];sensitivity=[]
for (fam,K,U),g in a.groupby(['family','K','U']):
 mat=g.pivot(index='id',columns='arm',values='us');ix=mat.index
 bands=p.set_index('id').loc[ix,'band']
 total=mat.sum()
 main=(K,U)==(500,20)
 j=mat.Join.to_numpy()
 grp=[np.where(bands.values==key)[0] for key in sorted(bands.unique())]
 sel=np.column_stack([rng.choice(l,(20000,len(l))) for l in grp])
 sim=mat.values[sel].sum(axis=1)
 im={b:i for i,b in enumerate(mat.columns)}
 sj=sim[:,im['Join']]
 rr=d[(d.K==K)&(d.U==U)&d.id.isin(ix)].groupby(['rep','arm']).us.sum().unstack()
 for b in peers+['Best','Oracle','Published','Single']:
  if b in peers:L=[b]
  elif b=='Published':L=['Dist','BS']
  elif b=='Single':L=['Plain','One','Lazy','Dist','BS']
  else:L=peers
  c=total[L].idxmin();base=mat[c].values
  denom=sim[:,[im[l] for l in L]].min(axis=1)
  rb=rr[L].min(axis=1).values
  leave=total[L].values[None,:]-mat[L].values
  leave=leave.min(axis=1)
  if b=='Oracle':
   base=mat[L].min(axis=1).values;denom=base[sel].sum(axis=1)
   c='per graph';rb=np.full(7,np.nan);leave=base.sum()-base
  gain=1-j.sum()/base.sum()
  low,hi=np.quantile(1-sj/denom,[.025,.975])
  loo=1-(j.sum()-j)/leave
  rwin=int((rr.Join.values<rb).sum()) if b!='Oracle' else None
  rows.append(dict(family=fam,K=K,U=U,vs=b,chosen=c,graphs=len(ix),roots=int(g[g.arm=='Join'].n.sum()),ref_ms=sum(base)/1e3,join_ms=sum(j)/1e3,gain=gain,low=low,high=hi,wins=int((j<base).sum()),rwin=rwin,medgain=np.median(1-j/base),loo_min=loo.min(),loo_max=loo.max()))
  if main and b!='Oracle':
   for rep,t in enumerate(rr.Join):
    rounds.append(dict(family=fam,vs=b,rep=rep,gain=1-t/rb[rep],ref_us=rb[rep],join_us=t))
 if main:
  for k in sorted(bands.unique()):
   z=mat.loc[bands==k]
   t=z.sum();c=t[peers].idxmin()
   per.append(dict(family=fam,band=k,num=len(z),chosen=c,join_ms=t.Join/1000,ref_ms=t[c]/1000,gain=1-t.Join/t[c],**{k:t[k]/1000 for k in peers}))
  for k in ix:
   t=mat.drop(k).sum();c=t[peers].idxmin()
   sensitivity.append(dict(family=fam,omitted=k,chosen=c,gain=1-t.Join/t[c]))
 for arm,sub in g.groupby('arm'):
  z=sub[['visits','reverse','passes','emitted','classes','budget','filled','terminal','filter']].sum().to_dict()
  summary.append(dict(family=fam,K=K,U=U,arm=arm,total_ms=sub.us.sum()/1000,init_ms=sub.build_us.sum()/1000,init_share=sub.build_us.sum()/sub.us.sum(),**z))
v=pd.DataFrame(rows);s=pd.DataFrame(summary)
v.to_csv('results/contrasts.csv',index=False)
s.to_csv('results/costs.csv',index=False)
pd.DataFrame(per).to_csv('results/scale.csv',index=False)
pd.DataFrame(sensitivity).to_csv('results/omit.csv',index=False)
pd.DataFrame(rounds).to_csv('results/rounds.csv',index=False)
print(v.query("family=='GFN' and K==500 and U==20").round(5).to_string(index=False))
print(v.query("vs=='Best' and K==500 and U==20").round(5).to_string(index=False))
print(v.query("vs=='Best' and family=='GFN'").round(5).to_string(index=False))
print(s.query("family=='GFN' and K==500 and U==20").round(6).to_string(index=False))

