import pandas as pd,numpy as np,sys,json,hashlib
from pathlib import Path
out=Path(sys.argv[1] if len(sys.argv)>1 else 'results');out.mkdir(exist_ok=True)
keys=['uid','layout'];idx=keys+['arm'];rng=np.random.default_rng(223514)
x=pd.read_csv('raw/verify.csv')
q=pd.read_csv('raw/native.csv')
assert len(q)==len(x) and not q.duplicated(keys).any()
f=x.merge(q,on=keys+['n'],validate='1:1').merge(pd.read_csv('raw/account.csv'),on=keys+['classes'],validate='1:1')
assert len(f)==len(x) and f.target.eq(f.refhash).all()
for prefix in ['auto','tag']:
 assert (f[prefix+'P'].eq(0)|f.paid.eq(f[prefix+'Paid'])).all()
f.drop(columns=['seconds']).to_csv(out/'verified.csv',index=False)
c=pd.read_csv('raw/challenge.csv');assert len(c)==56*len(x) and not c.duplicated(idx+['r']).any()
assert c.groupby(idx).size().eq(7).all() and c.groupby(keys+['r']).pos.nunique().eq(8).all()
c['ms']=c.elapsed/c.rep*1e-6
t=c.groupby(idx).ms.median().unstack()
h=f.set_index(keys).join(t);h.to_csv(out/'challenge.csv')
d=pd.read_csv(out/'graphs.csv').merge(f[keys+['fresh','visits','paid','reverse']],on=keys,validate='1:1')
s=[];facts=[]
def test(group,v,a,opt):
 y=v.groupby(['band','id'])[[a]+opt].sum().sort_index()
 fixed=y[opt].sum().idxmin()
 bands=y.index.get_level_values(0)
 inds=[np.where(bands==j)[0] for j in sorted(set(bands))]
 r=np.hstack([rng.choice(m,size=(10000,len(m))) for m in inds])
 vals=y.values[r].sum(1);lo,hi=np.quantile(1-vals[:,0]/vals[:,1:].min(axis=1),[.025,.975])
 s.append(dict(db=v.db.iloc[0],group=group,n=len(v),crystals=len(y),method=a,against='+'.join(opt),best=fixed,
  test_ms=y[a].sum(),ref_ms=y[fixed].sum(),gain=1-y[a].sum()/y[fixed].sum(),low=lo,high=hi,won=(y[a]<y[fixed]).sum()))
for db,v in h.groupby('db'):
 for group,u in [('all',v),('standard',v[(v.B==27)&(v.index.get_level_values('layout')=='block')]),('permuted',v[v.index.get_level_values('layout')=='random'])]:
  for method,prefix in [('Auto',''),('TagCost','Tag')]:
   for opts in [['VG'+prefix],['VF'+prefix],['KeyJoin','Lift27'],['KeyJoin','Lift27','VG'+prefix,'VF'+prefix]]:test(group,u,method,opts)
for db,v in d.groupby('db'):
 for name,z in [('uniqueWL',v[v.fresh==1]),('not27',v[v.B!=27]),('complete',v[v.missing==0]),('incomplete',v[v.missing>0])]:
  if not len(z):continue
  for m in ['Auto','Tag']:test(name,z,m,['MS2','Cache2','Cache3','KeyJoin','Lift27'])
 for name,u in [('all',v)]+[(str(b),z)for b,z in v.groupby('B')]:
  for m in ['auto','tag']:
   on=u[m+'P']>0;z=u[on]
   facts.append(dict(db=db,B=name,arm=m,n=len(u),active=len(z),diff_layout=((z.p!=z[m+'P'])|(z.B!=z[m+'B'])).sum(),
   keyslots=u.visits.sum(),foldslots=z[m+'Visits'].sum()+u[~on].visits.sum(),paid=u.paid.sum(),
   events=z[m+'Events'].sum()+u[~on].paid.sum(),keyratio=z.visits.sum()/z[m+'Visits'].sum(),
   eventratio=z.paid.sum()/z[m+'Events'].sum(),classes=u.classes.sum()))
pd.DataFrame(s).to_csv(out/'counter.csv',index=False);pd.DataFrame(facts).to_csv(out/'complexity.csv',index=False)
print(pd.DataFrame(s).query("group in ['all','standard','uniqueWL','not27']").round(5).to_string(index=False))
print(pd.DataFrame(facts).round(3).to_string(index=False))

