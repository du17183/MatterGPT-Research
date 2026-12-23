"""Reproduce target bootstrap and sensitivity from the self-contained archive. Python 3 plus NumPy."""
import csv,numpy as np,collections,json
from pathlib import Path as P
def rows(f):return list(csv.DictReader(open('evidence/'+f+'.csv',encoding='utf-8-sig')))
meta={r['id']:r for r in rows('prompt_targets')}
z=rows('prompt_pairs')
a=collections.defaultdict(list)
for r in z:a[r['target'],int(r['seed'])].append((int(r['raw']),int(r['constrained'])))
ids=sorted(meta);assert len(ids)==128
assert len(a)==384 and all(len(v)==8 for v in a.values())
p=np.array([[a[i,s] for i in ids] for s in [9301,9302,9303]])
assert p.shape==(3,128,8,2)
assert p.sum((0,1,2)).tolist()==[2130,2765]
c=rows('C2_target')
assert list(x['target']for x in c)==ids
assert all([int(r['C0']),int(r['C2'])]==v.tolist() for r,v in zip(c,p.sum((0,2))))
print('NumPy',np.__version__,'default_rng',type(np.random.default_rng(1152026).bit_generator).__name__)
totals=[]
def interval(label,mask):
 raw=p[:,mask,:,:];n=raw.shape[1]
 rates=raw.mean(2);v=(rates[:,:,1]-rates[:,:,0]).mean(0)
 rng=np.random.default_rng(1152026)
 w=rng.multinomial(n,np.repeat(1/n,n),size=20000).astype(float)
 d=w@v/n
 bounds=np.nanquantile(d,[.025,.975],method='linear')*100
 x,y=raw.sum((0,1,2))
 result=dict(group=label,n=n,proposals=24*n,raw=int(x),constrained=int(y),net=int(y-x),pp=100*v.mean(),lo=bounds[0],hi=bounds[1])
 print(result);totals.append(result)
 if label=='all':
  assert np.allclose(bounds,[16.927083333333,24.609375],atol=1.e-10,rtol=0)
  for t in ['integers','choice']:
   g=np.random.default_rng(1152026)
   ii=g.integers(n,size=(20000,n)) if t=='integers' else g.choice(n,size=(20000,n),replace=True)
   print('sensitivity only',t,np.quantile(v[ii].mean(1),[.025,.975])*100)
  print('original target order identical to CSV')
for label in ['all','A','B','consistent','discordant']:
 mask=[(label=='all' or meta[i]['category']==label or label==('consistent' if meta[i]['system_001']==meta[i]['system'] else 'discordant'))for i in ids]
 interval(label,mask)
exposure={r['target_id']:int(r['D20000_composition_n']) for r in rows('composition_exposure')if r['panel']=='test'}
assert set(exposure)==set(ids) and sum(v>0 for v in exposure.values())==32
for seen in [True,False]:interval('training_overlap' if seen else 'training_absent',[(exposure[i]>0)==seen for i in ids])
with open('evidence/recomputed_ci.csv','w')as h:
 w=csv.DictWriter(h,fieldnames=totals[0]);w.writeheader();w.writerows(totals)
for group in ['all','A','B']:
 y=next(x for x in totals if x['group']==group)
 h=next(x for x in rows('registered_effects')if x['stratum']==group and x['contrast']=='C2−C0' and x['metric']=='valid')
 assert np.allclose(np.array(json.loads(h['ci95']))*100,[y['lo'],y['hi']],atol=1e-10,rtol=0)
print('P116 PASS')

# The conditional bootstrap law of the integer paired net count.
v=p.sum((0,2));net=v[:,1]-v[:,0];n=len(net);off=int(net.min())
pmf=np.bincount(net-off)/n
dist=np.array([1.])
for _ in range(n):dist=np.convolve(dist,pmf)
assert abs(dist.sum()-1)<1e-12 and int(net.sum())==635
k=np.searchsorted(dist.cumsum(),[.025,.975],side='left')
print('discrete convolution (left inverse CDF) counts',k+n*off,'percentage points',(k+n*off)*100/(n*24))
print('CDF below and at each quantile',dist.cumsum()[k-1],dist.cumsum()[k])

