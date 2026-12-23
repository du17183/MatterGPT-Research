from pathlib import Path
import numpy as np,pandas as pd,sys
inputs=pd.read_csv('results/systems.csv')
calcs=[];perf=[];rounds=[];sums=[]
for label in sys.argv[1:] or ['dev','hold','gen']:
 s=inputs.query('panel==@label').set_index('id')
 d=pd.concat([pd.read_csv(p) for p in sorted(Path('raw').glob('times_'+label+'_*.csv'))],ignore_index=True)
 d['kernel_ns']=d.charge_ns+d.heavy_ns
 k=3 if label=='hold' else 1
 assert len(d)==len(s)*4*k and d.ok.eq(1).all() and d.groupby('id').hash.nunique().eq(1).all()
 assert d.groupby(['rep','id','arm']).size().eq(1).all() and d.groupby('id').core.nunique().eq(1).all()
 assert (d.query("arm in ['Z','S']").hits==d.query("arm in ['Z','S']").pi).all()
 assert d.query("arm=='Z'").eval('h_hits==pi').all()
 assert d.query("arm=='L'").ts_run.eq(1).all() and not d.fallback.sum()
 assert d.kernel_ns.le(d.wall_ns).all()
 assert set(s.index)==set(d.id)
 for (i,rep),a in d.groupby(['arm','rep']):
  sums.append(dict(panel=label,arm=i,rep=rep,rows=len(a),calls=a.calls.sum(),pi=a.pi.sum(),inner_hits=a.hits.sum(),heavy_skips=a.h_hits.sum(),lapack=a.ts_run.sum(),fallback=a.fallback.sum(),checked=a.ok.sum(),wall=a.wall_ns.sum()/1e9,kernel=a.kernel_ns.sum()/1e9,heavy=a.heavy_ns.sum()/1e9))
 for metric in ['wall_ns','kernel_ns','heavy_ns']:
  y=d.pivot(index=['id','rep'],columns='arm',values=metric)/1e9
  v=s.join(y.groupby(level=0).median());v['metric']=metric
  calcs.append(v.reset_index())
  if metric=='heavy_ns':continue
  for rep in sorted(d.rep.unique()):
   one=y.xs(rep,level='rep').sum()
   rounds.append(dict(panel=label,metric=metric,rep=rep,**one.to_dict(),NtoZ=100*(1-one.Z/one.N),StoZ=100*(1-one.Z/one.S)))
  for db,w in [('all',v),*list(v.groupby('db'))] if label!='dev' else [('all',v)]:
   # One cluster per composition, stratified by source or original group.
   z=w.groupby(['db','comp'])[['N','L','S','Z']].sum()
   rng=np.random.default_rng(312672)
   b=np.zeros((10000,4))
   for _,q in z.groupby(level=0):
    b+=q.values[rng.integers(0,len(q),size=(10000,len(q)))].sum(1)
   for base,arm in ['NL','NS','NZ','LS','LZ','SZ']:
    ix=list(z);a=z[base];c=z[arm];lo,hi=np.quantile((1-b[:,ix.index(arm)]/b[:,ix.index(base)])*100,[.025,.975])
    gain=a-c
    leave=(1-(c.sum()-c)/(a.sum()-a))*100
    perf.append(dict(panel=label,db=db,metric=metric,base=base,arm=arm,clusters=len(z),records=len(w),before=a.sum(),after=c.sum(),pct=(1-c.sum()/a.sum())*100,low=lo,high=hi,
                     wins=(gain>0).sum(),median_pct=np.median(1-c/a)*100,top=gain.idxmax()[1],drop_top_pct=leave.loc[gain.idxmax()],leave_min=leave.min(),leave_max=leave.max()))
pd.concat(calcs,ignore_index=True).to_csv('results/by_case.csv',index=False)
pd.DataFrame(sums).to_csv('results/arms.csv',index=False)
pd.DataFrame(rounds).to_csv('results/rounds.csv',index=False)
ef=pd.DataFrame(perf);ef.to_csv('results/effects.csv',index=False)
print(ef.query("db=='all' and (metric=='wall_ns' or (base=='S' and arm=='Z'))")[['panel','metric','base','arm','before','after','pct','low','high','wins','drop_top_pct']].round(4).to_string(index=False))
print(ef.query("db!='all' and metric=='wall_ns' and arm=='Z' and base in ['N','S']")[['db','base','pct','low','high','wins']].round(2).to_string(index=False))

