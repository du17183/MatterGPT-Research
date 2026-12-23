from bound import *
from panels import group,feature
from threadpoolctl import threadpool_limits
spec=load(C/'protocol.json')
def forecast_bank(X,Y,Z,k):
 pred=fit_predict(X,Y,Z,k)
 def reg(ids,z):
  model=ExtraTreesRegressor(n_estimators=256,random_state=seed+k,n_jobs=4,min_samples_leaf=3,max_features=.5)
  return model.fit(X[ids],Y[ids]-X[ids,0]).predict(z)+z[:,0]
 O=np.zeros(len(Y))
 for tr,te in KFold(5,shuffle=True,random_state=seed+k).split(X):O[te]=reg(tr,X[te])
 err=Y-O
 y=reg(np.arange(len(X)),Z)
 assert np.allclose(-abs(y[:,None]-centers),pred['residual'])
 c=cls(y[:,None,None]+err,centers[:,None])
 pred['emp']=(np.stack([(c==v).sum(-1)for v in range(3)],-1)+.5)/(len(err)+1.5)
 pred['blend']=.5*pred['mix']+.5*pred['emp']
 return pred
def reorder(D):
 def v(t):return t.reshape((-1,6,6,6)+t.shape[2:]).swapaxes(2,3)
 return {k:v(z)for k,z in D.items()}
def oof(s):
 rows=read(A/'reference.csv');rng=np.random.default_rng(s)
 X=np.load(A/'reference.npy');Y=labels('reference')
 idx={r['id']:j for j,r in enumerate(rows)}
 slices=np.split(rng.permutation(len(X)),[216,432,684,936])
 Z=collections.defaultdict(list);panels=[];ledger=[]
 for t,h in enumerate(slices[:-1]):
  h=np.array(sorted(h,key=lambda j:H('dfl-groups/'+rows[j]['system'])))
  groups=group([rows[j]for j in h]);ho=np.array([idx[r['id']] for g in groups for r in g])
  tr=np.setdiff1d(np.arange(len(X)),ho)
  assert set(ho)==set(h) and not set(ho)&set(tr)
  D=forecast_bank(X[tr],Y[tr],X[ho],s-seed)
  for k,v in D.items():Z[k].append(v)
  N=len(ho)//6
  panel=np.stack([rng.permutation(N).reshape(-1,6) for _ in range(spec['repacks'])])
  panels.append(panel.reshape(-1,6)+sum(len(v)for v in slices[:t])//6)
  for j,num in enumerate(ho):ledger.append(dict(seed=s,fold=t,id=rows[num]['id'],system=rows[num]['system'],ix=num,localpool=j//6,train_n=len(tr)))
  print('OOF',s,t,len(ho),len(tr),flush=True)
 assert len({r['id']for r in ledger})==len(ledger)==936
 ledger.extend(dict(seed=s,fold=-1,id=rows[num]['id'],system=rows[num]['system'],ix=num,localpool=-1,train_n=0) for num in slices[-1])
 emit(A/f'folds_{s}.csv',ledger)
 ind=np.array([r['ix']for r in ledger if r['fold']>=0])
 reblocks=np.concatenate(panels)
 assert reblocks.shape==(26*spec['repacks'],6) and (np.bincount(reblocks.ravel())==spec['repacks']).all()
 np.savez_compressed(A/f'oof_{s}.npz',**{k:np.concatenate(v)for k,v in Z.items()},ix=ind,reblocks=reblocks)
def test_scores():
 X=np.load(A/'reference.npy');Y=labels('reference');Z=np.load(A/'test.npy')
 pred=reorder(forecast_bank(X,Y,Z,0))
 np.savez_compressed(A/'test_matrix.npz',**pred)
if __name__=='__main__':
 check('screen.sha256');check('design.sha256')
 assert load(R/'ceiling.json')['release'] and not (A/'test_labels.csv').exists()
 assert not os.environ.get('CUDA_VISIBLE_DEVICES')
 with threadpool_limits(limits=1):
  for s in plan['seeds']:oof(s)
  test_scores()
