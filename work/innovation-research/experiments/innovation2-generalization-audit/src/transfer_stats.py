from common import *
cfg=get(C/'transfer.json')
tt=[q['id'] for q in get(D/'external_queries.json')];n=len(tt)
by=defaultdict(list)
for r in read(R/'transfer_matches.csv'):by[r['arm'],r['target']].append(r)
out=[];agg=[];pairs=[]
methods=['B1','B2','B3ref','U']
banks=['First','All']+['Random'+str(i) for i in range(8)]
boot=np.random.default_rng(cfg['seed']).multinomial(n,np.ones(n)/n,size=cfg['draws'])
avg=[];mov=[]
for b in banks+['Random']:
 if b!='Random':
  arr=np.zeros((n,4,4))
  for j,t in enumerate(tt):
   for i,m in enumerate(methods):
    slots=by[b+'_'+m,t];assert [int(r['rank']) for r in slots]==list(range(1,7))
    v=[max(int(a['hit']) for a in slots[:k]) for k in [1,3,6]]+[sum(a['status']!='EMPTY' for a in slots)]
    out.append(dict(bank=b,target=t,method=m,top1=v[0],top3=v[1],top6=v[2],sent=v[3]))
    arr[j,i]=v
  if b.startswith('Random'):avg.append(arr.copy())
 else:arr=np.mean(avg,axis=0)
 for i,m in enumerate(methods):
  agg.append(dict(bank=b,method=m,N=n,**dict(zip(['top1','top3','top6','sent'],arr[:,i].sum(0)))))
 d=arr[:,3,2,None]-arr[:,:3,2]
 lo,hi=np.quantile(boot@d/n,[.025,.975],axis=0)
 for j,m in enumerate(methods[:-1]):
  v=d[:,j]
  pairs.append(dict(bank=b,method='U',baseline=m,n=n,won=(v>0).sum(),lost=(v<0).sum(),delta_pp=v.mean()*100,lo_pp=lo[j]*100,hi_pp=hi[j]*100,relative_pct=v.sum()/arr[:,j,2].sum()*100))
 print(b,'@6',arr[:,:,2].sum(0),'paired U - baseline pp (lower,upper)',np.round(np.array([100*d.mean(0),100*lo,100*hi]).T,2).tolist())
 if b!='Random':
  for name,mask in [('complete',arr[:,0,3]==6),('short',(arr[:,0,3]<6)&(arr[:,0,3]>0)),('empty',arr[:,0,3]==0)]:
   mov.append(dict(bank=b,subset=name,N=int(mask.sum()),**dict(zip(methods,map(int,arr[mask,:,2].sum(0))))))
emit(R/'transfer_per_formula.csv',out);emit(R/'transfer_summary.csv',agg);emit(R/'transfer_pairs.csv',pairs);emit(R/'transfer_support.csv',mov)
