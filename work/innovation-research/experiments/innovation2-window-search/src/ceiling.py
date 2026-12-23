"""Static, point and probability controls. Exhaustive hindsight on dev only before release."""
from panels import *
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier, ExtraTreesRegressor, HistGradientBoostingClassifier
import itertools
cfg=load(C/'plan.json');seed=cfg['seed'];width=cfg['tolerance'];centers=np.array(cfg['centers_eV'])
def labels(split):
 lookup={r['id']:float(r['mbj'])for r in read(A/(split+'_labels.csv'))}
 return np.array([lookup[v['id']]for v in read(A/(split+'.csv'))])
def cls(y,t):return np.where(y<t-width,0,np.where(y>t+width,2,1))
def fit_predict(X,y,Z,shift=0):
 options=dict(n_estimators=256,random_state=seed+shift,n_jobs=4,min_samples_leaf=3,max_features=.5)
 out={}
 residual=ExtraTreesRegressor(**options).fit(X,y-X[:,0]).predict(Z)+Z[:,0]
 out['opt']=-abs(Z[:,0,None]-centers)
 out['residual']=-abs(residual[:,None]-centers)
 codes=cls(y[:,None],centers)
 for key,model in [('RF',RandomForestClassifier(**options)),('ET',ExtraTreesClassifier(**options))]:
  out[key]=np.array(model.fit(X,codes).predict_proba(Z)).transpose(1,0,2)
 out['HGB']=np.stack([HistGradientBoostingClassifier(max_iter=90,max_leaf_nodes=10,min_samples_leaf=14,learning_rate=.065,l2_regularization=2,early_stopping=False,random_state=seed+shift).fit(X,g).predict_proba(Z)for g in codes.T],axis=1)
 out['mix']=(out['RF']+out['ET']+out['HGB'])/3
 for name,v in out.items():
  if v.ndim==3:
   assert np.allclose(v.sum(axis=2),1)
   out[name]=(v+.0001)/1.0003
 return out
def target(split):return np.array([float(r['target'])for r in read(A/(split+'.csv'))]).reshape(-1,6)
def select(z,tar):
 t=np.searchsorted(centers,tar.ravel())
 return {k:v[np.arange(len(v)),t].reshape(tar.shape+v.shape[2:]) for k,v in z.items()}
def forecast(split):
 X=np.load(A/'reference.npy');Y=labels('reference')
 Z=np.load(A/(split+'.npy'))
 pred=select(fit_predict(X,Y,Z),target(split))
 np.savez_compressed(R/(split+'_forecast.npz'),**pred)
 return pred
def ranks(pred):return {k:np.argsort(-(v if v.ndim==2 else v[:,:,1]),axis=1,kind='stable') for k,v in pred.items()}
def ceiling(split):
 pred=dict(np.load(R/(split+'_forecast.npz')));rank=ranks(pred)
 t=target(split);Y=labels(split).reshape(-1,6)
 h=(cls(Y,t)==1).astype(int)
 assert (h==(abs(Y-t)<=width)).all()
 combos=np.array(list(itertools.combinations(range(6),3)))
 scores=h[:,combos].sum(-1)
 G=scores.max(1);assert np.array_equal(G,np.minimum(h.sum(1),3))
 table=[];roll={}
 for k,s in rank.items():
  y=np.take_along_axis(h,s,axis=1);base=y[:,:3].sum(1)
  def oracle(n):return y[:,:n].sum(1)+np.minimum(3-n,y[:,n:].sum(1))
  roll[k]=dict(hits=int(base.sum()),nonempty=int((base>0).sum()),first_locked=int(oracle(1).sum()),first_two_locked=int(oracle(2).sum()))
 for j in range(len(h)):
  row=dict(pool=j,target=t[j,0],eligible=int(h[j].sum()),oracle=int(G[j]))
  row.update({k:int(h[j,s[j,:3]].sum())for k,s in rank.items()});table.append(row)
 emit(R/(split+'_ceiling.csv'),table)
 emit(R/(split+'_triples.csv'),[dict(pool=j,slots='-'.join(map(str,c)),hits=int(scores[j,l])) for j in range(len(h))for l,c in enumerate(combos)])
 best=max(roll,key=lambda v:roll[v]['hits']);base=roll[best]['hits'];need=max(base+5,math.ceil(1.05*base))
 u=dict(split=split,pools=len(h),budget=3*len(h),all_available=int(h.sum()),oracle=int(G.sum()),empty=int((G==0).sum()),roll=roll,best=best,required=need,release=bool(G.sum()>=need))
 print(u,flush=True);save(R/(split+'_ceiling.json'),u)
if __name__=='__main__':
 check('screen.sha256')
 for op in sys.argv[1:]:
  f,split=op.split('-')
  if split=='test':assert load(R/'dev_ceiling.json')['release']
  {'rank':forecast,'bound':ceiling}[f](split)
