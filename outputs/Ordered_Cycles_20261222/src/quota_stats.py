import pandas as pd,numpy as np
a=pd.read_csv('raw/quota.csv');assert len(a)==39*2*4*9
a['us']=a.ns/a.batch/1000
z=[];r=np.random.default_rng(48753)
for opt,v in a.groupby('opt'):
 t=v.groupby(['band','id','arm']).us.median().unstack()
 bs=np.column_stack([r.choice(ix,(20000,len(ix))) for ix in t.groupby(level='band').indices.values()])
 tot=v.groupby(['rep','arm']).us.sum().unstack()
 for c in ['Reverse','NoUStop','NoKStop']:
  lo,hi=np.quantile(1-t.Join.values[bs].sum(axis=1)/t[c].values[bs].sum(axis=1),[.025,.975])
  z.append(dict(opt=opt,ref=c,join_ms=t.Join.sum()/1000,ref_ms=t[c].sum()/1000,gain=1-t.Join.sum()/t[c].sum(),low=lo,high=hi,wins=(t.Join<t[c]).sum(),rounds=(tot.Join<tot[c]).sum()))
m=pd.DataFrame(z);print(m.to_string(index=False));m.to_csv('results/quota.csv',index=False)

