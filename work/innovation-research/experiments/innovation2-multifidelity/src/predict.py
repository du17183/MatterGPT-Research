"""Response-free decisions for both strata. Prediction never accesses the validation archive."""
from family import *
import time
from sklearn.ensemble import HistGradientBoostingRegressor
from concurrent.futures import ProcessPoolExecutor
from threadpoolctl import threadpool_limits
def fitmix(X,y,Z,s):
 folds=np.zeros((len(y),3));idx=np.full(len(y),-1)
 for i,(tr,te) in enumerate(KFold(5,shuffle=True,random_state=s).split(X)):
  T,S,W=pair(X[tr],y[tr],X[te],s)
  a,b,c=terms(T,S,W,y[te]);folds[te]=np.c_[a,b,c];idx[te]=i
  assert not set(tr)&set(te)
 a,b,c=folds.T
 assert idx.min()==0 and idx.max()==4 and a.sum()>0
 # Minimize a*lambda^2 -2*b*lambda on [0,1]. Normalize by curvature, not by donor count.
 g=float(np.clip(b.sum()/a.sum(),0,1))
 local=forest(ExtraTreesRegressor(**opts(s,30)),X,np.c_[a,b],Z)
 A1,B1=local@a,local@b
 h=np.clip(np.divide(B1,A1,out=np.full_like(B1,g),where=A1>1.e-12),0,1)
 return h,g,np.c_[idx,folds,A1[:len(y)]*0+g]
def hurdle(X,y,Z,s,ps,pt,extra,suf):
 h,g,oof=fitmix(X,y,Z,s)
 T,S,W=pair(X,y,Z,s);p,q=event(T,W),event(S,W)
 extra['oof'+suf]=oof;extra['lambda'+suf]=h
 if not suf:
  extra['T']=T;extra['S']=S;extra['W']=W
 for name,coef in [('direct',0.),('shift',1.),('half',.5),('global',g),('local',h)]:
  z=np.broadcast_to(coef,(len(T),))[:,None]
  ps[name+suf]=p+(q-p)*z
  pt[name+suf]=median(np.c_[T,S],np.c_[W*(1-z),W*z])
 for name,t in [('direct',T),('shift',S)]:
  assert np.allclose(pt[name+suf],median(t,W))
def controls(X,Y,Z,s,ps,pt,extra,suf):
 # Standard conditional forest distributions; do not split the mass at zero.
 for k in ['qrf','qdelta']:
  m=k=='qdelta';v=Y-X[:,0]*m
  w=forest(ExtraTreesRegressor(**opts(s)),X,v,Z)
  t=np.maximum(0.,v[None,:]+Z[:,0,None]*m)
  ps[k+suf]=event(t,w);pt[k+suf]=median(t,w)
  pt[('delta' if m else 'reg')+suf]=np.maximum(0.,w@v+Z[:,0]*m)
  pt[('hgb_delta' if m else 'hgb')+suf]=np.maximum(0.,HistGradientBoostingRegressor(loss='absolute_error',max_iter=120,max_leaf_nodes=10,min_samples_leaf=14,l2_regularization=2,learning_rate=.065,early_stopping=False,random_state=s).fit(X,v).predict(Z)+Z[:,0]*m)
 if suf=='_nogap':
  # Input col 0 is replaced by zero, hence no residual or shift model is needed.
  for k in ['qdelta','delta','hgb_delta']:pt.pop(k+suf)
  ps.pop('qdelta'+suf)
  for k,v in fit_predict(X,Y,Z,s-seed).items():
   if v.ndim==3:ps[k+suf]=v[...,1]
  return
 D=forecast_bank(X,Y,Z,s-seed)
 for k,v in D.items():
  if v.ndim==3:ps[k+suf]=v[...,1]
 if suf=='_base' and s==seed:
  b,f,u,names=features(reorder(D),Z.reshape(-1,6,6,178))
  assert names==load(C/'features.json')
  prev=np.load(C/'previous_models.npz')
  def oldscore(t):
   F=np.clip((f-prev[str(t)+'_mu'])/prev[str(t)+'_sd'],-5,5)
   return b+.25*np.tanh(F@prev['mse_'+str(t)])
  M=np.mean([oldscore(t) for t in spec['seeds']],axis=0)
  extra['oldmse']=M;extra['oldidx']=u
def one(s):
 start=time.perf_counter();ps={};pt={};extra={}
 Y=labels('reference')
 with threadpool_limits(limits=1):
  for suf in ('','_base','_nogap'):
   x=inp('reference',not suf);z=inp('fresh',not suf)
   if suf=='_nogap':x[:,0]=0;z[:,0]=0
   else:hurdle(x,Y,z,s,ps,pt,extra,suf)
   controls(x,Y,z,s,ps,pt,extra,suf)
   print(s,suf or 'full',round(time.perf_counter()-start,2),flush=True)
  pt['opt']=inp('fresh',False)[:,0]
  for v in ps.values():assert v.shape==(1440,6) and np.isfinite(v).all() and v.min()>=-1e-10 and v.max()<=1+1e-10
  for v in pt.values():assert v.shape==(1440,) and np.isfinite(v).all() and v.min()>=0
  for prefix,out in zip(['prob','point','extra'],[ps,pt,extra]):
   np.savez_compressed(R/f'{prefix}_{s}.npz',**out)
  return dict(seed=s,seconds=time.perf_counter()-start)
def pool(k):
 stats=[dict(np.load(R/f'{k}_{s}.npz'))for s in spec['seeds']]
 return {n:np.mean([v[n]for v in stats],axis=0)for n in stats[0]}
def commit():
 P=pool('prob');pt=pool('point')
 np.savez_compressed(R/'point.npz',**pt)
 np.savez_compressed(R/'prob.npz',**P)
 acts={k:action(v)for k,v in P.items()}
 for s in spec['seeds']:
  acts.update({f'{k}@{s}':action(v) for k,v in np.load(R/f'prob_{s}.npz').items()})
 prev=np.load(R/f'extra_{seed}.npz')
 M=prev['oldmse'];J=np.array([assignment(m) for m in M])
 acts['previous_mse']=J,prev['oldidx'][np.arange(len(J))[:,None],np.arange(6),J]
 acts['previous_blend']=action(np.load(R/f'prob_{seed}.npz')['blend_base'])
 acts['opt_distance']=action(-abs(pt['opt'][:,None]-centers))
 acts['delta_distance']=action(-abs(pt['delta'][:,None]-centers))
 acts['hgb_distance']=action(-abs(pt['hgb_delta'][:,None]-centers))
 rows=read(A/'fresh.csv')
 emit(R/'actions.csv',[dict(method=name,block=b,pool=i,request=int(j),target=centers[j],slots=' '.join(map(str,U[b,i])),ids=' '.join(rows[(b*6+i)*6+t]['id']for t in U[b,i])) for name,(J,U)in acts.items() for b,jj in enumerate(J)for i,j in enumerate(jj)])
 print('Locked',len(acts),'methods and seed checks, each',len(rows)//2,'slots')
if __name__=='__main__':
 check('screen.sha256')
 assert load(R/'upper.json')['release'] and not (A/'fresh_labels.csv').exists()
 with ProcessPoolExecutor(3) as executor:cost=list(executor.map(one,spec['seeds']))
 emit(R/'cost.csv',cost);commit()
