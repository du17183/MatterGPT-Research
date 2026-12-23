from search import *
from scipy.stats import binomtest
def interval(v):
 u=np.percentile(v,[2.5,97.5]);return [round(float(x),5) for x in u]
def stats(q):
 static=read(R/f'{q}_static.csv');f=read(R/f'{q}_events.csv')
 ids=read(A/f'{q}.csv');y=labels(q).reshape(-1,6,6)
 n=len(y);assert n in (12,36)
 names=list(dict.fromkeys(a['method']for a in static))+policies
 res={k:np.zeros((n,6),int) for k in names};flags={k:np.zeros((n,6),bool)for k in names}
 details=[]
 def add(k,b,p,t,num,u,obs):
  j=int(np.searchsorted(centers,t))
  assert not flags[k][b,j] and len(set(u))==3 and 0<=min(u)<=max(u)<6
  flags[k][b,j]=1;res[k][b,j]=num
  feedback=cls(y[b,p,u],t);assert int((feedback==1).sum())==num
  if obs is not None:assert list((feedback==1).astype(int)if k=='binary'else feedback)==obs
  for i,hit in zip(u,feedback):
   ix=36*b+p*6+i
   details.append(dict(method=k,block=b,local_pool=p,local_item=i,query_id=ids[ix]['id'],target=t,mbj=y[b,p,i],hit=int(hit==1)))
 for r in read(R/f'{q}_static_actions.csv'):
  add(r['arm'],int(r['block']),int(r['pool']),float(r['target']),int(r['hits']),list(map(int,r['selected'].split(','))),None)
 for r in f:
  add(r['mode'],int(r['block']),int(r['pool']),float(r['target']),int(r['hits']),list(map(int,r['ids'].split(','))),list(map(int,r['feedback'].split(','))))
 assert all(a.all()for a in flags.values())
 for k in names:
  d=[t['query_id']for t in details if t['method']==k];assert len(d)==len(set(d))==18*n
  for b in range(n):
   cnt=collections.Counter(t['local_pool']for t in details if t['method']==k and t['block']==b);assert sorted(cnt.values())==[3]*6
 emit(R/f'{q}_transactions.csv',details)
 gen=np.random.default_rng(seed);W=gen.multinomial(n,[1/n]*n,size=cfg['resamples'])
 hits=np.stack([r.sum(1) for r in res.values()]);served=np.stack([(r>0).sum(1)for r in res.values()])
 best=int(hits[:-1].sum(1).argmax())
 out=[]
 for ix,k in enumerate(names):
  d=hits[-1]-hits[ix];v=W@d;win=int((d>0).sum());loss=int((d<0).sum())
  out.append(dict(method=k,hits=int(hits[ix].sum()),rate=round(float(hits[ix].sum()/(18*n)),6),served=int(served[ix].sum()),delta_vs_method=int(d.sum()),ci_hits=interval(v),ci_pp=interval(100*v/(18*n)),win=win,tie=n-win-loss,loss=loss,sign_p=round(binomtest(win,win+loss).pvalue,6) if win+loss else None,**{'t'+str(c):int(res[k][:,j].sum()) for j,c in enumerate(centers)}))
 emit(R/f'{q}_policies.csv',out)
 emit(R/f'{q}_blocks.csv',[dict(block=j,**{k:int(hits[l,j])for l,k in enumerate(names)}) for j in range(n)])
 boot=hits@W.T
 v=boot[-1]-np.max(boot[:-1],axis=0)
 lower=interval(v)
 def count(k):return out[names.index(k)]['hits']
 a,b=out[-1],out[best];need=math.ceil(b['hits']*1.05)
 conditions=dict(number=a['hits']>=need,ci_positive=b['ci_hits'][0]>0 and lower[0]>0,reach=a['served']>=b['served'],increment=all(a['hits']>count(k)for k in ['update','binary','order','edge']))
 switch={}
 for k in names[:-1]:
  ref=res[k];dx=res['ordinal']-ref
  switch[k]=dict(gained=int(dx[dx>0].sum()),lost=int(-dx[dx<0].sum()),gained_targets=int(((ref==0)&(dx>0)).sum()),lost_targets=int(((ref>0)&(dx<0)).sum()))
 valinfo={}
 for k in policies:
  vs=[r for r in f if r['mode']==k and r['step']=='0']
  valinfo[k]={key:round(sum(float(r[key])for r in vs),5) for key in ('static','recourse','perfect_expert')}
 o=dict(part=q,n=n,query_budget=n*18,baseline=b,proposed=a,rel_pct=round(100*(a['hits']/b['hits']-1),5),need=need,simultaneous_max_sensitivity=lower,guard=conditions,passes=all(conditions.values()),switch=switch,model_values=valinfo)
 print(q,b['method'],b['hits'],a['hits'],conditions)
 save(R/f'{q}_stats.json',o)
if __name__=='__main__':
 for q in sys.argv[1:]:stats(q)
