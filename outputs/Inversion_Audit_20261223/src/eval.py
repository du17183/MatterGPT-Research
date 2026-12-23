from pathlib import Path
import numpy as np,pandas as pd,json,sys
from sklearn.model_selection import GroupKFold
from sklearn.ensemble import ExtraTreesClassifier,HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.base import clone
def frame(mode,kind):
 d=pd.concat([pd.read_csv('data/'+s+'.csv',keep_default_na=False).assign(domain=s) for s in (['dev'] if mode=='dev' else ['B','F','W'])]).set_index('uid')
 b=pd.read_csv('data/'+mode+'_base.csv',index_col=0).loc[d.index].astype(float)
 if kind=='extra':b=b.join(pd.read_csv('data/'+mode+'_extra.csv',index_col=0))
 assert b.index.is_unique and not b.isna().any().any()
 y=d.y.values;g=d.chem.values
 d=d[['source','domain','chem','y','ys']].copy()
 d['eligible']=b.inv.astype(bool)
 d['invcount']=b.ops;d['collision']=b.collision
 d['prior']=b.prompt.replace(-1,.5)
 d['topo']=1-b.inv
 return d,b
def weight(g):
 ix,counts=np.unique(g,return_counts=True,return_inverse=True)[1:]
 return 1/counts[ix]
def loss(y,p):
 p=np.clip(p,.005,.995)
 return -np.log(np.where(y==1,p,1-p))
def measure(y,p,g):
 w=weight(g);h=p>=.5
 def avg(a):return np.average(a,weights=w)
 ba=np.mean([np.average(h[y==c]==c,weights=w[y==c]) for c in (0,1)])
 order=np.argsort(-p,kind='stable'); i=order[min(len(p)-1,np.searchsorted(w[order].cumsum(),w.sum()*.25))]
 # fractional inclusion of boundary ties
 keep=(p>p[i]);b=(p==p[i]);q=keep.astype(float)+b*(.25*w.sum()-sum(w[keep]))/sum(w[b])
 return dict(n=len(y),groups=len(set(g)),nll=avg(loss(y,p)),brier=avg((np.clip(p,.005,.995)-y)**2),ba=ba,auc=roc_auc_score(y,p,sample_weight=w),top=np.average(y,weights=w*q))
def learn(b,d,mode,kind,dev=None,bt=None):
 preds={};g=d.chem.values
 if mode=='dev':
  bt=b;dev=d
  folds=list(GroupKFold(5).split(bt,dev.y,g))
 else:
  assert not set(g)&set(dev.chem);folds=[(np.arange(len(dev)),np.arange(len(d)))]
 ret=d.copy();ret['fold']=-1
 for j,(i,t) in enumerate(folds):ret.iloc[t,ret.columns.get_loc('fold')]=j
 assert (ret.fold>=0).all()
 for name in (['simple','base','hint'] if kind=='base' else ['extra','plus']):
  cols=[c for c in b.columns if c not in ['prompt','sg']]
  if name=='simple':cols=cols[:cols.index('inv')]
  if name in ('hint','plus'):cols+=['prompt','sg']
  X=bt[cols].values;V=b[cols].values
  y=dev.y.values
  assert not any(c in cols for c in ('y','ys','uid','source','header','domain'))
  for a,mod in [('et',ExtraTreesClassifier(n_estimators=240,max_features=.65,min_samples_leaf=3,random_state=44101,n_jobs=1)),('gb',HistGradientBoostingClassifier(max_iter=120,learning_rate=.06,max_leaf_nodes=15,l2_regularization=2,min_samples_leaf=15,early_stopping=False,random_state=44101))]:
   vals=np.full(len(d),np.nan)
   for i,t in folds:
    obj=clone(mod);w=weight(dev.chem.values[i]);obj.fit(X[i],y[i],sample_weight=w/w.mean());vals[t]=obj.predict_proba(V[t])[:,1]
   assert np.isfinite(vals).all()
   preds[name+'_'+a]=vals
  preds[name+'_avg']=(preds[name+'_et']+preds[name+'_gb'])/2
  print(name,len(cols),flush=True)
 for k,p in preds.items():ret[k]=p
 return ret
def run(mode,kind):
 d,b=frame(mode,kind)
 if mode=='dev':pred=learn(b,d,mode,kind)
 else:
  dev,bt=frame('dev',kind);pred=learn(b,d,mode,kind,dev,bt)
 path='results/'+mode+'_'+kind
 models=[q for q in pred.columns if '_' in q]
 if kind=='base':models+=['prior','topo']
 else:
  base=pd.read_csv('results/'+mode+'_base_pred.csv',index_col=0).loc[d.index]
  for q in models:pred.loc[~d.eligible,q]=base.loc[~d.eligible,q.replace('extra','base').replace('plus','hint')]
 scores=pd.DataFrame([dict(model=q,**measure(d.y.values,pred[q].values,d.chem.values)) for q in models]).set_index('model')
 pred.to_csv(path+'_pred.csv');scores.to_csv(path+'_score.csv')
 print(scores.round(5).to_string())
 if mode=='dev' and kind=='base':
  ans={}
  for side in ['base','hint','simple']:
   k=scores.loc[scores.index.str.startswith(side+'_')].nll.idxmin()
   y=d.y.values;p=pred[k].values;g=d.chem.values
   oracle=np.where(d.eligible.values,y,p);m=measure(y,oracle,g)
   m['perfect_nll']=float(np.average(np.where(d.eligible.values,0.,loss(y,p)),weights=weight(g)))
   ans[side]=dict(key=k,baseline=scores.loc[k].to_dict(),ceiling=m,relative=1-m['perfect_nll']/scores.loc[k].nll)
  Path('results/bound.json').write_text(json.dumps(ans,indent=2))
if __name__=='__main__':run(sys.argv[1],sys.argv[2])
