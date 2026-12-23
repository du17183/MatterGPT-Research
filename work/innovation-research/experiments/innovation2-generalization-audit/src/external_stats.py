from common import *
cfg=get(C/'acquisition.json');bank=get(R/'acquired.json');queries=get(D/'external_queries.json')
tt=[q['id'] for q in queries];n=len(tt)
by=defaultdict(list)
for r in read(R/'external_matches.csv'):by[r['arm'],r['target']].append(r)
agg=[];out=[];vec={}
for m in bank:
 top=[];used=[set() for k in range(3)];missing=0
 for t in tt:
  rows=by[m,t];assert [int(r['rank']) for r in rows]==list(range(1,7))
  vals=[]
  for i,k in enumerate([1,3,6]):
   used[i].update(int(r['donor']) for r in rows[:k] if r['donor'])
   vals.append(max(int(r['hit']) for r in rows[:k]))
  missing+=sum(r['status']=='EMPTY' for r in rows)
  top.append(vals)
  out.append(dict(target=t,method=m,top1=vals[0],top3=vals[1],top6=vals[2],sent=sum(r['status']!='EMPTY' for r in rows)))
 vec[m]=np.array(top,dtype=float)
 agg.append(dict(method=m,N=n,**{k:a for k,a in zip(['top1','top3','top6'],map(int,vec[m].sum(0)))},rate6=100*vec[m][:,2].mean(),missing=missing,used1=len(used[0]),used3=len(used[1]),used6=len(used[2])))
emit(R/'external_per_formula.csv',out)
rand=[m for m in vec if m.startswith('Random')]
vec['Random']=np.mean([vec[m] for m in rand],axis=0)
agg.append(dict(method='Random',**{k:np.mean([v[k] for v in agg if v['method'] in rand]) for k in agg[0] if k!='method'}))
emit(R/'external_summary.csv',agg)
pair=[]
boot=np.random.default_rng(cfg['seed']).multinomial(n,np.ones(n)/n,size=cfg['draws'])
for m in ['Match','Multi','Six','FL','Free','All']:
 for ref in [v for v in vec if v!=m]:
  diff=vec[m]-vec[ref];lo,hi=np.quantile(boot@diff/n,[.025,.975],axis=0)
  for j,k in enumerate([1,3,6]):
   d=diff[:,j];x=vec[m][:,j];y=vec[ref][:,j]
   a=dict(method=m,baseline=ref,cutoff=k,n=n,won=int((d>0).sum()),lost=int((d<0).sum()),common=int((x*y).sum()) if ref!='Random' else 'NA',delta_pp=100*d.mean(),lo_pp=100*lo[j],hi_pp=100*hi[j],relative_pct=100*d.sum()/y.sum())
   pair.append(a)
   if k==6 and m in ['Match','Multi'] and ref not in rand:print(m,ref,*[round(x,3) if isinstance(x,float) else x for x in list(a.values())[4:]])
emit(R/'external_pairs.csv',pair)
