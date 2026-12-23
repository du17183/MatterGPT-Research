from intake import *
import numpy as np,sys
def metadata(domain):
 return rows(A/f'roster_{domain}.csv'),rows(A/f'pairs_{domain}.csv')
def order(domain):
 P,H=metadata(domain)
 return np.array([int(x['i'])for x in H]),np.array([int(x['j'])for x in H])
def label_file(d):
 P,H=metadata(d)
 need={r['id']for r in P}
 if d=='M':
  clean=[json.loads(v)for v in (E/'innovation2-batch12/data/views.jsonl').open()]
  pool={x['material']:x['band_gap'] for x in clean if x['material']in need}
 elif d=='J':
  pool={x['jid']:x['optb88vdw_bandgap'] for x in source()if x['jid']in need}
 else:
  from extension import allmp
  pool={x['id']:x['band_gap'] for x in allmp() if x['id']in need}
 assert set(pool)==need
 emit(A/f'gap_{d}.csv',[dict(id=x['id'],gap=pool[x['id']])for x in P])
def labels(d):
 p,_=metadata(d);L=rows(A/f'gap_{d}.csv');assert [r['id']for r in p]==[r['id']for r in L]
 y=np.array([float(r['gap'])for r in L]);assert np.isfinite(y).all()and min(y)>=0
 return y
def data(d):
 z=np.load(A/f'features_{d}.npz');x={}
 x['chem']=z['base']
 x['header']=np.c_[x['chem'],z['simple'][:,[0,3]]]
 x['simple']=np.c_[x['chem'],z['simple']]
 x['quotient']=np.c_[x['simple'],z['quotient']]
 x['full']=np.c_[x['quotient'],z['zero'],z['nonzero']]
 for v in x.values():assert np.isfinite(v).all()
 return x
def masks(d,y=None):
 _,q=metadata(d);i,j=order(d)
 same,ext,equal,agree=[np.array([int(h[n])for h in q],bool)for n in ('same','ext','sg_equal','agreement')]
 m={'all':np.ones(len(q),bool),'same':same,'same_ext':same&ext}
 if y is not None:
  high=abs(y[i]-y[j])>=.5
  m.update(primary=high&same,strict=high&same&ext,all_large=high,positive=high&same&(np.minimum(y[i],y[j])>0),same_spacegroup=high&equal,same_consistent=high&same&agree,small=same&~high&(y[i]!=y[j]),nonidentical=same&(y[i]!=y[j]))
 return m
def bounds(d,labelled):
 P,H=metadata(d);i,j=order(d);x=data(d)
 y=labels(d)if labelled else None
 out=[];el=np.array([r['el']for r in H]);f=np.array([r['formula']for r in H])
 diff={k:np.max(abs(v[i]-v[j]),1)>1e-8 for k,v in x.items()}
 for lab,m in masks(d,y).items():
  if m.sum()==0:continue
  _,idx,cnt=np.unique(f[m],return_inverse=True,return_counts=True)
  w=1/cnt[idx]/len(cnt)
  o=dict(domain=d,subset=lab,pairs=int(m.sum()),formula=len(cnt),elements=len(set(el[m])))
  for k,a in diff.items():
   o[k+'_separated']=int(a[m].sum())
   o[k+'_optimistic']=round(float(.5+.5*w@a[m]),6)
  o['additional']=int(sum(m&diff['full']&~diff['quotient']))
  out.append(o)
  if lab in ('same','primary','strict'):print(d,lab,o)
 emit(R/(d+('_support.csv'if labelled else '_bound.csv')),out)
if __name__=='__main__':
 for d in sys.argv[1:]:
  if d[0]=='+':
   label_file(d[-1]);bounds(d[-1],True)
  else:bounds(d,False)
