from eval import *
def summarize(stage):
 x=pd.read_csv('results/'+stage+'_base_pred.csv',index_col=0)
 z=pd.read_csv('results/'+stage+'_extra_pred.csv',index_col=0)
 x=x.join(z[[n for n in z.columns if n not in x]])
 assert x.index.is_unique and x.groupby('chem').fold.nunique().max()==1
 assert np.array_equal(x.loc[~x.eligible,'base_avg'],x.loc[~x.eligible,'extra_avg'])
 rng=np.random.default_rng(630188)
 out=[]
 for key,part,yy in [('all',x,'y'),('eligible',x[x.eligible],'y'),('wide',x[x.ys>=0],'ys')]:
  g=part.chem.values;y=part[yy].values
  for a,b in [('base_avg','extra_avg'),('hint_avg','plus_avg'),('simple_avg','base_avg'),('base_et','extra_et'),('base_gb','extra_gb')]:
   u=part[a].values;v=part[b].values
   q=pd.DataFrame(dict(a=loss(y,u),b=loss(y,v),g=g)).groupby('g').mean()
   l=q.values
   d=np.vstack([l[rng.integers(len(l),size=(500,len(l)))].mean(1) for _ in range(20)])
   lo,hi=np.quantile((1-d[:,1]/d[:,0])*100,[.025,.975])
   r=measure(y,u,g);t=measure(y,v,g)
   out.append(dict(panel=stage,sample=key,base=a,method=b,groups=r['groups'],n=r['n'],base_loss=r['nll'],loss=t['nll'],pct=100*(1-t['nll']/r['nll']),low=lo,high=hi,base_ba=r['ba'],ba=t['ba'],base_top=r['top'],top=t['top'],won=((v>=.5)==y).__and__((u>=.5)!=y).sum(),lost=((v>=.5)!=y).__and__((u>=.5)==y).sum(),correct_groups=sum(l[:,1]<l[:,0]),worse_groups=sum(l[:,1]>l[:,0])))
 print(stage,pd.crosstab(x.invcount,x.y).to_dict(),flush=True)
 r=pd.DataFrame(out);r.to_csv('results/'+stage+'_pairs.csv',index=False)
 print(r.query('base=="base_avg" or (base=="simple_avg" and sample=="all")').round(5).to_string(index=False))
 detail=[]
 for key,w in [('all',x),*list(x.groupby('fold')),*list(x.groupby('source'))]:
  for mod in ['prior','topo','simple_avg','base_avg','extra_avg']:
   u=w.y.values;v=w[mod].values>=.5
   detail.append(dict(panel=key,method=mod,n=len(w),zero=sum(u==0),one=sum(u==1),tp=sum(v&(u==1)),tn=sum((~v)&(u==0)),fp=sum(v&(u==0)),fn=sum((~v)&(u==1)),loss=np.average(loss(u,w[mod].values),weights=weight(w.chem.values))))
 pd.DataFrame(detail).to_csv('results/'+stage+'_breakdown.csv',index=False)
for q in sys.argv[1:]:summarize(q)

