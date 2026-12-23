from panels import *
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier, ExtraTreesRegressor, HistGradientBoostingClassifier
import itertools
cfg=load(C/'plan.json');seed=cfg['seed'];width=cfg['tolerance'];centers=np.array(cfg['centers_eV'])
def labels(split):
 lookup={r['id']:float(r['mbj'])for r in read(A/(split+'_labels.csv'))}
 return np.array([lookup[v['id']]for v in read(A/(split+'.csv'))])
def cls(y,t):return np.where(y<t-width,0,np.where(y>t+width,2,1))
def fit_predict(X,y,Z,shift=0):
 options=dict(n_estimators=256,random_state=seed+shift,n_jobs=1,min_samples_leaf=3,max_features=.5)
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
def forecast_bank(X,Y,Z,k):
 pred=fit_predict(X,Y,Z,k)
 def reg(ids,z):
  model=ExtraTreesRegressor(n_estimators=256,random_state=seed+k,n_jobs=1,min_samples_leaf=3,max_features=.5)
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
def features(data,X):
 prob={k:v[...,1] for k,v in data.items() if v.ndim==5}
 p=prob['blend']
 winners,b=top3(p)
 def scores(v):return np.take_along_axis(np.broadcast_to(v,p.shape),winners,axis=-1)
 z=scores(p)
 fs={}
 for key,v in prob.items():fs[key]=scores(v).sum(-1)
 fs.update(top=z[...,0],mid=z[...,1],last=z[...,2],uni=(z*(1-z)).sum(-1),any=1-(1-z).prod(-1),rest=p.sum(-1)-b)
 fs['disagree']=scores(np.stack([prob[k]for k in ['RF','ET','HGB','emp']]).std(0)).sum(-1)
 fs['low']=scores(data['blend'][...,0]).sum(-1)
 fs['imbalance']=scores(abs(data['blend'][...,0]-data['blend'][...,2])).sum(-1)
 fs['gaperr']=scores(-data['residual']).mean(-1)
 fs['lowerr']=scores(-data['opt']).mean(-1)
 fs['lowbias']=scores(np.clip(X[:,:,:,0][:,:,None,:]-centers[:,None],-4.,4.)).mean(-1)
 fs['zero']=scores((X[:,:,:,0][:,:,None,:]<=0.001)*1.).mean(-1)
 fs['price']=b*centers
 for i,n in [(1,'energy'),(2,'density'),(3,'size'),(4,'spacegroup'),(5,'species'),(10,'electronegativity')]:
  fs['joint_'+n]=(scores(X[:,:,:,i][:,:,None,:])*z).sum(-1)
 D=np.stack(list(fs.values()),-1)
 assert np.isfinite(D).all()
 return b,D,winners,list(fs)
