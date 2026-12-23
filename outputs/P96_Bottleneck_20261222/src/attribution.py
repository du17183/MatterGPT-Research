import os,json,re,csv,hashlib
from pathlib import Path
import pandas as pd,numpy as np
R,OLD,A,E=[Path(os.environ[k]) for k in ('R','OLD','A','E')]
def load(f):return json.loads(Path(f).read_bytes())
def phases(r):
 p=r['result']['diagnostics']['phase_seconds']
 return pd.Series(dict(gfn_total=p['get_inner_p_target'],relax_total=sum(q for k,q in p.items() if k.startswith('relax')),metric=p['get_metric_tensor']))
prev=pd.read_csv(OLD/'raw/new.csv')
hist=prev[prev.arm.isin(['QY','B'])].copy()
hist=pd.concat([hist,hist.folder.apply(lambda f:phases(load(OLD/f/'receipt.json')))],axis=1)
hist['other']=hist.wall_s-hist.gfn_total-hist.relax_total-hist.solve_s-hist.metric
hist.to_csv('raw/history.csv',index=False)
def summarize(tab,cols,stem):
 ls=[]
 for (arm,pr),g in tab.groupby(['arm','protocol']):
  for tag,sub in [('all',g),*g.groupby('band')]:
   x=sub.groupby('id')[cols].median().sum()
   base=sub.groupby('id').wall_s.median().sum()
   for c in cols:
    ls.append(dict(arm=arm,protocol=pr,band=tag,n=sub.id.nunique(),reps=len(sub)//sub.id.nunique(),stage=c,sec=x[c],total=base,share=x[c]/base,additive_share=sub[c].sum()/sub.wall_s.sum(),raw_s=sub[c].sum(),raw_total=sub.wall_s.sum()))
 out=pd.DataFrame(ls);out.to_csv('results/'+stem+'.csv',index=False)
 print(out.query("arm=='QY' and protocol=='native' and band=='all'")[['stage','sec','total','share','additive_share']].round(5).to_string(index=False))
summarize(hist,['gfn_total','relax_total','solve_s','metric','other'],'prior')
m=pd.read_csv('raw/meter.csv')
assert len(m)==126 and m.same.sum()==m.samec.sum()==126 and m.native_n.eq(1).all()
m=pd.concat([m,m.apply(lambda r:phases(load(f'raw/profile/{r.rep}_{r.id}_{r.arm}_{r.protocol}/receipt.json')),axis=1)],axis=1)
# P95 captured the bound method on the decoder before class-level metering.
m=m.drop(columns=['gfn','gfn_n'])
m['wall_s']=m.wall;m['wrapper']=m.helper-m.native
m['target_assembly']=m.gfn_total-m.nbf-m.helper
m['graph_other']=m.Sgraph-m.Sneighbor
m['relax_other']=m.relax_total-m.Sgraph-m.Smodel
m['other']=m.wall-m.gfn_total-m.relax_total-m.solve-m.metric
cols=['nbf','native','wrapper','target_assembly','Smodel','Sneighbor','graph_other','relax_other','solve','metric','other']
assert np.allclose(m[cols].sum(axis=1),m.wall) and m[cols].min().min()>-1e-6
m.to_csv('results/meter_resolved.csv',index=False)
summarize(m,cols,'exclusive')
print(m.groupby(['arm','protocol','band'])[['wall','nbf','native','relax','Smodel','solve']].sum().round(4))
st=m.query("arm=='QY' and protocol=='native'").groupby('id')[['native','wall','nbf','relax','solve']].median()
t=pd.read_csv('raw/native_ticks.csv');t['ring']=t.fn.str.contains('getring36|chkrng').astype(int)
q=t.groupby('id').ring.agg(['sum','size'])
q=st.join(q);q['sampled_ring_s']=q.native*q['sum']/q['size']
q.to_csv('results/pc_ceiling.csv');print(q.sum());print(t['lib'].value_counts()[:4])
print('gate',q.sampled_ring_s.sum()/q.wall.sum())
assert q.sampled_ring_s.sum()/q.wall.sum()>=.05
