from ceiling import *
from sklearn.model_selection import KFold
from scipy.optimize import linear_sum_assignment as lsa
perms=np.array(list(itertools.permutations(range(6))))
tri=np.array(list(itertools.combinations(range(6),3)))
def assignment(M):
 i,j=lsa(M,maximize=True)
 assert (i==np.arange(len(M))).all()
 return j
def top3(X):
 ix=np.argsort(-X,axis=-1,kind='stable')[...,:3]
 return ix,np.take_along_axis(X,ix,axis=-1).sum(-1)
def forecast_all(split):
 X=np.load(A/'reference.npy');Y=labels('reference');Z=np.load(A/(split+'.npy'))
 pred=fit_predict(X,Y,Z)
 def reg(tr,z):
  model=ExtraTreesRegressor(n_estimators=256,random_state=seed,n_jobs=4,min_samples_leaf=3,max_features=.5)
  return model.fit(X[tr],Y[tr]-X[tr,0]).predict(z)+z[:,0]
 pred_oof=np.zeros(len(X))
 for tr,te in KFold(5,shuffle=True,random_state=seed).split(X):pred_oof[te]=reg(tr,X[te])
 res=Y-pred_oof
 r=reg(np.arange(len(X)),Z)
 assert np.allclose(-abs(r[:,None]-centers),pred['residual'])
 c=cls(r[:,None,None]+res,centers[:,None])
 pred['emp']=(np.stack([(c==k).sum(-1)for k in range(3)],-1)+.5)/(len(res)+1.5)
 pred['blend']=.5*pred['mix']+.5*pred['emp']
 # Shape [block, pool, target, candidate, (category)]
 def order(v):
  arr=v.reshape((-1,6,6,6)+v.shape[2:]);return arr.swapaxes(2,3)
 a={k:order(v)for k,v in pred.items()}
 np.savez_compressed(R/(split+'_matrix.npz'),**a)
 return a
def scorematrix(v):return v if v.ndim==4 else v[...,1]
def agg(split):
 data=dict(np.load(R/(split+'_matrix.npz')))
 Y=labels(split).reshape(-1,6,6)
 assert np.all(target(split).reshape(-1,6,6)==centers[None,:,None])
 h=(cls(Y[:,:,None,:],centers[:,None])==1).astype(int)
 assert (h==(abs(Y[:,:,None,:]-centers[:,None])<=width)).all()
 n=len(h);identity=np.arange(6)
 edge=h[:,:,:,tri].sum(-1).max(-1)
 assert np.array_equal(edge,np.minimum(h.sum(-1),3))
 def opt(M):
  v=M[identity,perms].sum(-1)
  p=assignment(M);value=int(M[identity,p].sum())
  assert value==v.max()
  return value
 rows=[];audit=[]
 for b in range(n):
  ub=opt(edge[b])
  for name,v in data.items():
   idx,w=top3(scorematrix(v)[b]);pick=assignment(w)
   sold=np.take_along_axis(h[b],idx,axis=2).sum(-1)
   actual=sold[identity,pick]
   rows.append(dict(block=b,method=name,hits=int(actual.sum()),served=int((actual>0).sum()),same_order=int(np.trace(sold)),same_order_bound=int(np.trace(edge[b])),fix_mapping=int(edge[b,identity,pick].sum()),fix_choices=opt(sold),oracle=ub))
   for i,j in enumerate(pick):
    audit.append(dict(block=b,arm=name,pool=i,target=centers[j],selected=','.join(map(str,idx[i,j])),hits=int(actual[i]),edge_upper=int(edge[b,i,j])))
 emit(R/(split+'_static.csv'),rows);emit(R/(split+'_static_actions.csv'),audit)
 summary={m:{k:sum(r[k]for r in rows if r['method']==m)for k in list(rows[0])[2:]}for m in data}
 best=max(summary,key=lambda k:summary[k]['hits']);z=summary[best];need=max(z['hits']+5,math.ceil(z['hits']*1.05))
 o=dict(split=split,blocks=n,budget=n*18,summary=summary,best=best,require=need,release=z['oracle']>=need)
 save(R/(split+'_assignment_gate.json'),o);print(o)
if __name__=='__main__':
 check('screen.sha256');check('dev.sha256');check('allocation.sha256')
 for v in sys.argv[1:]:
  op,q=v.split('-')
  if q!='dev':assert load(R/'dev_assignment_gate.json')['release']
  {'predict':forecast_all,'aggregate':agg}[op](q)
