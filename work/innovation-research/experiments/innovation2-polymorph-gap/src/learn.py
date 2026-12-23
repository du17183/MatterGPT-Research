from support import *
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.linear_model import Ridge
from threadpoolctl import threadpool_limits
import time
from concurrent.futures import ProcessPoolExecutor
spec=read(C/'design.json')
def dedupe(x):
 return np.unique(x)
def ET(s):return ExtraTreesRegressor(random_state=s,n_estimators=144,max_features=.25,min_samples_leaf=4,n_jobs=1)
def fit(args):
 tr,te,l,s=args
 X,Y=data(tr),data(te)
 y=labels(tr)
 p,r=metadata(tr);q,z=metadata(te)
 i,j=order(tr);ii,jj=order(te)
 a=np.array([n['fold'] for n in r],int);b=np.array([n['fold']for n in z],int)
 if tr==te:
  work=np.flatnonzero(a!=l);hold=np.flatnonzero(b==l)
 else:
  work=np.arange(len(i));hold=np.flatnonzero([int(v['ext'])for v in z])
 take=dedupe(np.r_[i[work],j[work]]);probe=dedupe(np.r_[ii[hold],jj[hold]])
 assert not {p[k]['el']for k in take}&{q[k]['el']for k in probe}
 assert not {p[k]['id']for k in take}&{q[k]['id']for k in probe}
 assert not {p[k]['formula']for k in take}&{q[k]['formula']for k in probe}
 i,j=i[work],j[work];ii,jj=ii[hold],jj[hold]
 assert len(probe)>0 and len(work)>0
 ans={};mid={}
 seed=s
 with threadpool_limits(limits=1):
  for key,x in X.items():
   model=ET(seed).fit(x[take],y[take]);u=np.zeros(len(q));u[probe]=model.predict(Y[key][probe])
   ans['point_'+key]=u[ii]-u[jj];mid['point_'+key]=(u[ii]+u[jj])/2
  w=np.array([r[k]['formula']for k in work])
  counts=collections.Counter(w)
  weight=np.array([1/counts[k]for k in w])
  sign=np.sign(y[i]-y[j]);rng=np.random.default_rng(s)
  # True within-formula shuffling, preserving the histogram and all ties.
  false=y.copy()
  for f in sorted(counts):
   idx=np.unique(np.r_[i[w==f],j[w==f]])
   false[idx]=rng.permutation(false[idx])
  # Protocol negative control flips the orientation of all pairs in the same formula together.
  flip={v:rng.choice([-1.,1.])for v in sorted(counts)}
  for k,key in [('pair_simple','simple'),('pair_quotient','quotient'),('pair_full','full'),('flip','full'),('shuffle','full')]:
   a=X[key];b=Y[key];d=a[i]-a[j];m=(a[i]+a[j])/2;v=b[ii]-b[jj];n=(b[ii]+b[jj])/2
   t=sign if k!='flip' else sign*np.array([flip[g]for g in w])
   if k=='shuffle':t=np.sign(false[i]-false[j])
   model=ET(s).fit(np.r_[np.c_[d,m],np.c_[-d,m]],np.r_[t,-t],sample_weight=np.tile(weight,2))
   pred=(model.predict(np.c_[v,n])-model.predict(np.c_[-v,n]))/2
   ans[k]=pred;mid[k]=mid['point_full']
  scale=np.maximum(np.sqrt((weight[:,None]*d*d).sum(0)/weight.sum()),1e-5)
  model=Ridge(alpha=100.,fit_intercept=False).fit(d/scale,sign,sample_weight=weight)
  ans['ridge']=model.predict(v/scale);mid['ridge']=mid['point_full']
  assert np.allclose(ans['ridge'],-model.predict(-v/scale))
  assert np.max(np.abs(ans['point_chem'][[bool(int(z[h]['same']))for h in hold]]),initial=0)<1e-9
 return dict(source=tr,validation=te,fold=l,seed=s,train_n=len(take),train_pairs=len(work),predict_pairs=len(hold)),hold,ans,mid
def run(tr,te):
 if tr!=te:assert not (A/f'gap_{te}.csv').exists()
 ss=spec['seed']
 jobs=[(tr,te,j,s)for s in ss for j in (range(5) if tr==te else [-1])]
 P,H=metadata(te);d={};U=[];t=time.perf_counter()
 with ProcessPoolExecutor(min(12,len(jobs)))as ex:
  for a,hold,ans,mid in ex.map(fit,jobs):
   U.append(a)
   for k in ans:
    for nm,x in [(k,ans[k]),('center_'+k,mid[k])]:
     key=f"{nm}@{a['seed']}"
     v=d.setdefault(key,np.full(len(H),np.nan))
     assert np.isnan(v[hold]).all()
     v[hold]=x
 valid=np.array([tr==te or int(h['ext'])for h in H],bool)
 for k,v in d.items():assert np.array_equal(np.isfinite(v),valid)
 for k in list(ans.keys())+['center_'+z for z in ans]:
  d[k]=np.mean([d[f'{k}@{s}']for s in ss],0)
 np.savez_compressed(R/f'blind_{tr}{te}.npz',**d)
 emit(R/f'train_{tr}{te}.csv',U)
 print('Predicted',tr,te,int(valid.sum()),'seconds',round(time.perf_counter()-t,2),flush=True)
if __name__=='__main__':
 for a in sys.argv[1:]:run(*a)
