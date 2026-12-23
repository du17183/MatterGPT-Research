import os,hashlib
from pathlib import Path
import numpy as np,pandas as pd
x=pd.read_csv('results/capture_dev.csv')
p=Path(os.environ['P']);met=pd.read_csv(p/'results/meter_resolved.csv')
m=met.query('arm=="QY" and protocol=="native"').groupby('id')[['native','wall']].median()
rows=[]
for uid,y in x.groupby('id'):
 assert y.ref.eq(1).all()
 def read(i):
  with np.load('raw/dev/'+uid+'_'+str(i)+'.npz') as dat:return [dat[k].tobytes() for k in ('a','b','x')]
 data=read(1)
 assert all(read(i)==data for i in y.step)
 a=np.load('raw/dev/'+uid+'_1.npz');n=int(a['n'])
 assert not np.any(a['b'][n:].view('u8')) and np.all(a['a'][:n,n:].sum(1)==1)
 r=np.linalg.norm(a['a']@a['x']-a['b'],np.inf)
 extra=y.iloc[2:]; base=y.iloc[:2]; first=y.iloc[0]
 def time(g):return (g.factor_ns+g.solve_ns).sum()/1e9
 rows.append(dict(id=uid,n=n,f=len(a['b'])-n,calls=len(y),unique_kkt=1,equal_repeats=len(y)-1,pi_queries=len(extra),nonzero=0,resid_inf=r,lap_s=time(y),lap_pi_s=time(extra),first2_s=time(base),one_s=time(base.iloc[:1]),raw_eeq_s=y.eeq_ns_incl_trace.sum()/1e9,pi_eeq_s=extra.eeq_ns_incl_trace.sum()/1e9,raw_native_s=first.total_ns/1e9))
s=pd.DataFrame(rows).set_index('id').join(m);assert not s.isna().any().any()
s.to_csv('results/ceiling.csv');print(s.sum());print('n_affected',(s.pi_queries>0).sum(),'max residual',s.resid_inf.max())
print('top2',s.lap_pi_s.nlargest(2).sum()/s.lap_pi_s.sum())
print('fraction lap pi / native',s.lap_pi_s.sum()/s.raw_native_s.sum())
print('fraction lap all / native',s.lap_s.sum()/s.raw_native_s.sum())
print('fraction remaining lap / native corrected',s.first2_s.sum()/(s.raw_native_s-s.lap_pi_s).sum())
print('fraction remaining one / native corrected',s.one_s.sum()/(s.raw_native_s-s.lap_pi_s).sum())
