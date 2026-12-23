from eval import *
a=pd.read_csv('results/dev_base_pred.csv',index_col=0)
b=pd.read_csv('results/external_base_pred.csv',index_col=0)
assert not set(a.chem)&set(b.chem) and not set(a.index)&set(b.index)
assert not set(pd.read_csv('data/dev.csv').cif)&set(pd.read_csv('data/external.csv').cif)
out=[];cs=[];diff=[]
for mode,x in [('dev',a),('external',b)]:
 v=pd.read_csv('results/'+mode+'_extra_pred.csv',index_col=0)
 q=pd.read_csv('data/'+mode+'.csv',index_col=0)
 for k,g in x.groupby(['eligible','collision','y','ys']):
  out.append([mode,*k,len(g),g.chem.nunique()])
 # Additional transparency: train simple frequency estimators using the folds of the study.
 for c in ['prior','topo']:
  probs=np.zeros(len(x))
  for j in x.fold.unique():
   train=a.loc[a.fold!=j] if mode=='dev' else a
   test=(x.fold==j)
   w=weight(train.chem.values)
   m={}
   for k in [0,1]:
    mask=train[c].values==k
    m[k]=np.average(train.y.values[mask],weights=w[mask])
   probs[test]=x[c][test].map(m).to_numpy()
  cs.append(dict(panel=mode,rule=c,**measure(x.y.values,probs,x.chem.values)))
 # Additional within-system test. Only mixed-label systems, zero weight on homogeneous systems.
 mixed=[g for _,g in x.groupby('chem') if g.y.nunique()==2]
 for method in ['prior','topo','simple_avg','base_avg','extra_avg']:
  p=v[method] if method=='extra_avg' else x[method]
  vals=[]
  for g in mixed:
   u=p.loc[g.index[g.y==1]].values[:,None];z=p.loc[g.index[g.y==0]].values[None,:]
   vals.append(((u>z)+.5*(u==z)).mean())
  diff.append(dict(panel=mode,method=method,mixed=len(vals),within_rank=np.mean(vals)))
 rec=pd.read_csv('results/'+mode+'_all.csv')
 assert rec.groupby('uid').cif.nunique().max()==1 and rec.differs.sum()==0
 print(mode,'number of unique CIF files',q.cif.nunique(),len(q),'prompt mismatch',sum(x.y!=x.prior),'sensitive',sum(x.y!=x.ys),'in eligible',sum((x.y!=x.ys)&x.eligible))
pd.DataFrame(out,columns='panel eligible collision y ys n groups'.split()).to_csv('results/labels.csv',index=False)
for tag,r in [('within',diff),('calibration',cs)]:
 df=pd.DataFrame(r);df.to_csv('results/'+tag+'.csv',index=False);print(df.round(5).to_string(index=False))

