from pathlib import Path
import numpy as np,pandas as pd, json,sys
out=Path('results')
def effects(df,label):
 rng=np.random.default_rng(10221222)
 rows=[];rounds=[];ind=[];sens=[]
 metrics=['wall_s','core_s']+(['solve_s','solve_core_s'] if label=='new' else [])
 for (panel,pr),g in df.groupby(['panel','protocol']):
  v=g.groupby(['arm','band','id'])[metrics].median().reset_index().set_index(['arm','id']).sort_index()
  arms=sorted(g.arm.unique())
  for test,ref in [('Replay',a) for a in arms if a!='Replay']+[('Col','Slots'),('Slots','QY'),('QY','Q')]+([('Slots','Dense')] if 'Dense' in arms else []):
   a,b=v.loc[test],v.loc[ref]
   assert a.index.equals(b.index) and (a.band==b.band).all()
   for k in metrics:
    x=a[k].values;y=b[k].values
    if min(y.sum(),x.sum())==0:continue
    for i,idx in enumerate(a.index):
     ind.append(dict(panel=panel,protocol=pr,test=test,ref=ref,band=a.band.iloc[i],id=idx,metric=k,test_s=x[i],ref_s=y[i],saving_s=y[i]-x[i]))
    for band,sub in [('all',np.arange(len(a)))]+[(u,np.where(a.band.values==u)[0]) for u in 'SML']:
     X=x[sub];Y=y[sub]
     if Y.sum()==0:continue
     d=dict(panel=panel,protocol=pr,test=test,ref=ref,band=band,metric=k)
     strat=a.band.values[sub]
     ix=np.column_stack([rng.choice(np.flatnonzero(strat==h),size=(20000,(strat==h).sum())) for h in np.unique(strat)])
     denom=Y[ix].sum(axis=1);ok=denom>0
     bs=1-X[ix].sum(axis=1)[ok]/denom[ok]
     lo,hi=np.quantile(bs,[.025,.975])
     loo=1-(X.sum()-X)/(Y.sum()-Y+1.e-30)
     rows.append(d|dict(n=len(X),ref_s=Y.sum(),test_s=X.sum(),gain=1-X.sum()/Y.sum(),low=lo,high=hi,wins=int((X<Y).sum()),valid_resamples=int(ok.sum()),loo_min=loo.min(),loo_max=loo.max(),median_delta_s=np.median(Y-X)))
     if band!='all':continue
     for rep,j in g.groupby('rep'):
      tx=j[j.arm==test][k].sum();ty=j[j.arm==ref][k].sum()
      rounds.append(d|dict(rep=rep,ref_s=ty,test_s=tx,gain=1-tx/ty))
    if k=='wall_s' and label=='new':
     for i,idx in enumerate(a.index):
      sens.append(dict(panel=panel,protocol=pr,test=test,ref=ref,omit=idx,gain=1-(x.sum()-x[i])/(y.sum()-y[i]),whole_saved_s=y[i]-x[i],stage_saved_s=b.solve_s.iloc[i]-a.solve_s.iloc[i]))
 for tag,r in [('effects',rows),('rounds',rounds),('paired',ind),('omit',sens)]:
  if r:pd.DataFrame(r).to_csv(out/(label+'_'+tag+'.csv'),index=False)
 print(pd.DataFrame(rows).query("band=='all' and metric=='wall_s'")[['panel','protocol','test','ref','ref_s','test_s','gain','low','high','wins','loo_min','loo_max']].round(5).to_string(index=False))
def old():
 d=pd.read_csv('raw/solver.csv')
 assert len(d)==4320 and not d.duplicated(['id','protocol','arm','rep']).any()
 assert d.loc[d.arm!='TRF','exact'].eq(1).all()
 assert d.loc[d.protocol=='hard','physical'].max()<=15000
 effects(d,'hist')
 a=d[d.rep==0]
 a.groupby(['panel','arm','protocol']).agg(n=('id','size'),exact=('exact','sum'),equal_x=('same_x','sum'),denied=('denied','sum'),physical=('physical','sum'),maximum=('physical','max'),fallback=('fallback','sum'),clipped=('clipped','sum')).to_csv(out/'history_check.csv')
 trf=a[(a.protocol=='native')&a.arm.isin(['TRF','Replay'])].pivot(index='id',columns='arm',values='objective')
 trf['diff']=trf.TRF-trf.Replay;trf.to_csv(out/'history_target.csv')
 f=pd.read_csv('raw/fixed.csv')
 f.groupby(['panel','arm'])[['fg','physical','bad_base','bad_f','bad_g','bad_fg']].sum().to_csv(out/'identity.csv')
 print(trf['diff'].describe())
if __name__=='__main__':
 if sys.argv[1]=='old':old()
 else:effects(pd.read_csv('raw/new.csv'),'new')
