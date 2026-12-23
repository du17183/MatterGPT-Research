"""Out-of-fold pre-B3 estimates. No test labels are passed into fit."""
from inputs import *
from time import perf_counter
plan=read(C/'plan.json')
D=read(A/'pre.json');route=read(A/'route.json');Z=dict(np.load(A/'inputs.npz'))
ref=np.mean(Z['reference'],axis=0)
assert len(D)==len(route)==136
folds=[d['block'] for d in D]
def targets(y,train):
 def m(k):return y[D[k]['name']]
 u=np.asarray([[m(t)['comb'][sub(ix)]['y']for ix in T]for t in train],int)
 delta=u[:,K]-u[:,H]
 loss=np.any(delta<0,2);win=(delta[:,:,5]>0)&~loss
 app=np.array([[[x['valid'],x['eform_hit'],x['gap_hit'],x['joint']]for x in m(t)['proxy']]for t in train],float)
 return dict(action=win.astype(int)-loss.astype(int),noRisk=delta[:,:,5],sets=u[:,:,5],candidate=app)
def fit_predict(train,te,training,seed,only):
 counter=Counter(D[k]['target']for k in train)
 weight=np.array([1/counter[D[k]['target']] for k in train])
 y=targets(training,train);out={}
 ids=Z['swap'][te];ti=np.arange(len(te))[:,None]
 def fit(a,b,lab,sample,leaf=6):
  model=ExtraTreesRegressor(n_estimators=128,min_samples_leaf=leaf,max_features=.5,random_state=seed,n_jobs=1)
  model.fit(a,lab,sample_weight=sample)
  return model.predict(b)
 def estimate(k,features,outcome):
  x=Z[features];a=x[train].reshape(-1,x.shape[2]);b=x[te][ti,ids].reshape(-1,x.shape[2])
  if k=='noGap':
   a=np.delete(a,1,axis=1);b=np.delete(b,1,axis=1)
  v=fit(a,b,outcome.ravel(),np.repeat(weight,x.shape[1]))
  out[k]=v.reshape(-1,9)
 estimate('jointSwap','action',y['action'])
 if only:return out
 estimate('noRisk','action',y['noRisk'])
 estimate('noContext','local',y['action'])
 estimate('noGap','action',y['action'])
 rng=np.random.default_rng(seed)
 sham=np.stack([rng.permutation(a) for a in y['action']])
 estimate('shuffle','action',sham)
 x=Z['sets'];d=x.shape[-1]
 score=fit(x[train].reshape(-1,d),x[te].reshape(-1,d),y['sets'].ravel(),np.repeat(weight,20)).reshape(-1,20)
 out['setValue']=score[ti,K[ids]]-score[ti,H[ids]]
 u=Z['candidates'];a=u[train].reshape(-1,u.shape[-1]);b=u[te].reshape(-1,u.shape[-1])
 lab=y['candidate'].reshape(-1,4);wt=np.repeat(weight,6)
 def cand(k,s):
  s=s.reshape(-1,6)
  out[k]=s[ti,J[ids]]-s[ti,I[ids]]
 cand('jointPoint',fit(a,b,lab[:,3],wt,3))
 v=lab[:,0]>0
 pv=fit(a,b,lab[:,0],wt,3)
 pe,pg=[fit(a[v],b,lab[v,r],wt[v],3)for r in (1,2)]
 cand('factor',pv*pe*pg)
 # External database-only reference. Separate scale, independent fit, no B3 utility targets.
 aim=np.array([[D[k]['ef'],D[k]['gap']]for k in te])
 cand('catalog',-np.max(abs(Z['reference'][plan['seeds'].index(seed),te]-aim[:,None,:])/[.35,.5],axis=-1))
 return out
def split(f):
 te=np.array([k for k,d in enumerate(D) if d['domain']=='q'and(f=='only'or d['block']==f)])
 els={D[k]['el']for k in te}
 tr=np.array([k for k,d in enumerate(D)if (f!='only' or d['domain']=='pilot') and d['el']not in els])
 assert len(te)==(64 if f=='only'else 8)and not ({D[k]['el']for k in tr}&els)
 for k in ('target','formula'):
  src=D if k=='target' else route
  assert not {src[i][k] for i in tr}&{src[i][k]for i in te}
 return tr,te
def task(arg):
 f,seed=arg;start=perf_counter();tr,te=split(f)
 gold=read(A/'outcomes.json')
 training={D[i]['name']:gold[D[i]['name']] for i in tr}
 del gold
 assert not set(training)&{D[i]['name']for i in te}
 out=fit_predict(tr,te,training,seed,f=='only')
 print('fit',f,seed,len(tr),len(te),round(perf_counter()-start,2),flush=True)
 return f,seed,te,out
def execute():
 tasks=list(product(['only']+list('abcdefgh'),plan['seeds']))
 fields={}
 with ProcessPoolExecutor(15)as e:
  for f,seed,te,out in e.map(task,tasks):
   for k,p in out.items():
    label='pilotOnly' if f=='only'else k
    a=fields.setdefault(f'{label}@{seed}',np.full((64,9),np.nan))
    assert not np.isfinite(a[te]).any()
    a[te]=p
 for h in sorted({v.split('@')[0]for v in fields}):
  fields[h]=np.mean([fields[f'{h}@{s}']for s in plan['seeds']],axis=0)
 assert all(np.isfinite(x).all()for x in fields.values())
 fields['nextDiversity']=np.array([[z['distance']for z in r['swaps']]for r in route[:64]])
 np.savez_compressed(R/'predictions.npz',**fields)
if __name__=='__main__':
 save(R/'splits.json',{f:{a:[D[k]['name']for k in ix]for a,ix in zip(['train','test'],split(f))} for f in ['only']+list('abcdefgh')})
 execute()
