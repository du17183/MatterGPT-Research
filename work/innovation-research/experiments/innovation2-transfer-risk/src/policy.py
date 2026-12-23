"""Cross-fitted diagnostics. Predict actions before joining any outcomes to held decisions."""
from shared import *
from upper import stumps
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import ExtraTreesClassifier
from scipy.stats import binomtest
def treelearn(x,y,names,test,depth2=True):
 # exact shallow policy. Keep an unselected branch at zero net value
 mask=y!=0
 m,r=stumps(x[mask],names);m=m.astype('float32');y=y[mask].astype('float32')
 v=m@y
 def at(j,inv=False):
  f,t=r[j]
  sel=np.zeros(len(test),bool) if not j else test[:,names.index(f)]<=t
  name=(f+(' > ' if inv else ' <= ')+str(t)) if j else ('always U' if inv else 'always C')
  return sel^inv,name
 def pick(v,total):
  n=len(v);i=np.arange(n);tot=total.reshape(n)
  lo=v.argmax(1);hi=v.argmin(1);inv=v[i,lo]<(tot-v[i,hi])
  return np.maximum(v[i,lo],tot-v[i,hi]),np.where(inv,hi,lo),inv
 val,idx,inv=pick(v[None,:],np.array([y.sum()]))
 simple=at(idx[0],inv[0])
 if not depth2:return simple
 best=-1
 for i in range(0,len(m),96):
  w=v[i:i+96];a=(m[i:i+96]*y)@m.T
  lv,li,lf=pick(a,w);rv,ri,rf=pick(v[None,:]-a,y.sum()-w)
  j=int((lv+rv).argmax())
  if lv[j]+rv[j]>best:
   best=lv[j]+rv[j];rr=(i+j,li[j],lf[j],ri[j],rf[j])
 g,l,a,u,b=rr;m0,q=at(g);m1,q1=at(l,a);m2,q2=at(u,b)
 return simple,(np.where(m0,m1,m2),'if '+q+' then '+q1+' else '+q2)
def arrays():
 src=read(OUT/'X.csv');ft=list(src[0])[4:]
 data={(v['panel'],v['target'],v['bank']):v for v in src}
 a=[('MP',r)for r in read(OUT/'mp_outcomes.csv')]+[('JV',r)for r in read(OUT/'jv_outcomes.csv') if r['bank']!='All']
 v=[data[g,r['target'],r['bank']]for g,r in a]
 return (np.array([[float(o[k])for k in ft]for o in v]),np.array([int(r['delta'])for g,r in a]),ft,
         np.array([int(o['fold']) for o in v]),np.array([g=='JV' for g,r in a]),np.array([r['bank']=='First' for g,r in a]),v)
def train_trees(x,y):
 m=y!=0;assert len(set(y[m]))==2
 return ExtraTreesClassifier(n_estimators=256,min_samples_leaf=3,random_state=PLAN['seed'],n_jobs=1,max_features='sqrt').fit(x[m],y[m]>0)
def run():
 seal(CFG/'probes.sha256');seal(CFG/'features.sha256')
 X,Y,ft,F,J,I,meta=arrays();out=[];detail=[];cal=[]
 syskey={(p,str(t['id'])):tuple(sorted(t['formula'])) for p,file in [('MP','queries'),('JV','external_queries')] for t in get(D/(file+'.json'))}
 systems=[syskey[r['panel'],r['target']]for r in meta]
 for k in [-1,0,1,2,3,4]:
  oof=(k!=-1);section='JV_OOF' if oof else 'MP_to_JV'
  tr=(J&(F!=k)) if oof else ~J
  test=(J&(F==k)) if oof else J
  cfold=(k+1)%5;fit=tr&(F!=cfold);tune=tr&(F==cfold)&I
  def sy(z):return set(systems[j] for j in np.where(z)[0])
  assert not sy(test)&sy(tr) and not sy(fit)&sy(tune)
  tm=np.nonzero(test)[0];y=Y[tr];dis=y!=0
  print(section,k,'train systems',len(sy(tr)),'test systems',len(sy(test)),'disagreement rows',int(dis.sum()),flush=True)
  for fam in ['Q','QD','QDP']:
   cols=[i for i,s in enumerate(ft) if s[0] in fam];names=[ft[i] for i in cols];Z=X[:,cols];x=Z[tr];xt=Z[test]
   pred={};rules={}
   def add(name,p,r):
    pred[name]=np.asarray(p,dtype=float);rules[name]=r
   stump,tree=treelearn(x,y,names,xt);add('Stump',*stump);add('Tree2',*tree)
   if fam=='QD':
    for feature in ['D_best','D_gap16']:
     j=names.index(feature);add(feature,*treelearn(x[:,j:j+1],y,[feature],xt[:,j:j+1],False))
   log=make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=2000)).fit(x[dis],y[dis]>0)
   add('Logistic',log.predict_proba(xt)[:,1],'logit p>0.5')
   ens=train_trees(x,y)
   add('ExtraTrees',ens.predict_proba(xt)[:,1],'ET p>0.5')
   safe=train_trees(Z[fit],Y[fit]);s=safe.predict_proba(Z[tune])[:,1]
   cutoff=None
   for th in [.5,.65,.8]:
    t=Y[tune][s>th];n=int((t!=0).sum());w=int((t>0).sum())
    pv=binomtest(w,n,.5,alternative='greater').pvalue if n else 1.
    accepted=pv<=.05/3
    if cutoff is None and accepted:cutoff=th
    cal.append(dict(mode=section,fold=k,family=fam,threshold=th,tune_systems=len(s),selected=len(t),won=w,lost=n-w,p=pv,eligible=int(accepted)))
   add('Risk',np.zeros(len(xt)) if cutoff is None else safe.predict_proba(xt)[:,1]>cutoff,
       'fallback C' if cutoff is None else 'p>'+str(cutoff))
   for m,score in pred.items():
    detail.append(dict(mode=section,fold=k,family=fam,model=m,rule=rules[m],training_groups=len(sy(tr)),test_groups=len(sy(test))))
    for i,value in zip(tm,score):
     r=meta[i]
     out.append(dict(target=r['target'],bank=r['bank'],mode=section,fold=k,family=fam,model=m,score=float(value),choose_U=int(value>.5)))
 emit(OUT/'held_predictions.csv',out);emit(OUT/'fit_rules.csv',detail);emit(OUT/'risk_calibration.csv',cal)
 print('predictions',len(out))
if __name__=='__main__':run()
