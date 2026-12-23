from family import *
def ci(x):return [round(float(k),7)for k in np.percentile(x,[2.5,97.5])]
def subset_stats(y,X):
 return dict(n=len(y),zero_low=int(sum(X[:,0]==0)),zero_high=int(sum(y==0)),opened=int(sum((X[:,0]==0)&(y>0))),closed=int(sum((X[:,0]>0)&(y==0))),missing=int(X[:,-1].sum()),in_any=int((np.abs(y[:,None]-centers)<=.5).any(1).sum()))
def main():
 check('sealed.sha256');check('screen.sha256')
 y=labels('fresh');x=inp('fresh');assert y.shape==(1440,) and np.isfinite(y).all()
 rows=read(A/'fresh.csv');N=len(y)//36
 ar=read(R/'actions.csv');hits={};requests={};sets={};full=[];targets={};audit=[]
 stats=[];slices={'all':np.arange(N),'new':np.arange(18),'known':np.arange(18,N)}
 def items(b):return (b[:,None]*36+np.arange(36)).ravel()
 omega=np.abs(y[:,None]-centers)<=width
 max3=np.minimum(3,omega.reshape(N,6,6,6).sum(2))
 ub=max3[:,np.arange(6),perms].sum(-1).max(1)
 for k in dict.fromkeys(r['method']for r in ar):
  rr=[r for r in ar if r['method']==k]
  j=np.array([int(r['request']) for r in rr]).reshape(N,6)
  u=np.array([list(map(int,r['slots'].split()))for r in rr]).reshape(N,6,3)
  h=score(y,j,u)
  assert (h.sum(1)<=ub).all()
  hits[k]=h.sum(1);requests[k]=(h>0).sum(1)
  sets[k]=np.sort(u,axis=-1);targets[k]=j
  # Independent recomputation from the ID ledger.
  if '@' not in k:
   d=dict(zip([r['id']for r in rows],y))
   for r,z in zip(rr,h.ravel()):
    t=float(r['target']);assert sum(abs(d[i]-t)<=.5 for i in r['ids'].split())==z
    audit.extend(dict(method=k,block=r['block'],pool=r['pool'],id=i,target=t,y=d[i],hit=int(abs(d[i]-t)<=.5))for i in r['ids'].split())
   full.extend(dict(method=k,block=b,new=int(b<18),hits=hits[k][b],served=requests[k][b],upper=ub[b],**{'t'+str(t):int(v)for t,v in zip(centers,h[b,np.argsort(j[b])])})for b in range(N))
 for k in hits:
  for panel,b in slices.items():
   diff=(targets[k][b]!=targets['local'][b]) | (sets[k][b]!=sets['local'][b]).any(2)
   gain=hits['local'][b]-hits[k][b]
   stats.append(dict(method=k,panel=panel,n=len(b)*18,hits=int(hits[k][b].sum()),served=int(requests[k][b].sum()),changed=int(diff.sum()),wins_local=int((gain>0).sum()),loss_local=int((gain<0).sum()),ties=int((gain==0).sum())))
 emit(R/'hits.csv',stats);emit(R/'queries.csv',audit);emit(R/'blocks.csv',full)
 pts=dict(np.load(R/'point.npz'));probs=dict(np.load(R/'prob.npz'))
 ctl=[k for k in hits if k!='local' and '@'not in k]
 other=[k for k in pts if k!='local']
 errors={k:abs(v-y)for k,v in pts.items()}
 mae={k:v.reshape(N,36).mean(1) for k,v in errors.items()}
 brier={k:((p-omega)**2).mean(1)for k,p in probs.items()}
 out=[];fx=[];summary={}
 rng=np.random.default_rng(spec['boot_seed'])
 for name,b in slices.items():
  ids=items(b)
  pre=[q for q in slices.values() if len(q)<N] if name=='all' else [b]
  samples=np.concatenate([rng.choice(q,(spec['bootstrap'],len(q))) for q in pre],axis=1)
  best=max(ctl,key=lambda k:hits[k][b].sum());a=int(hits['local'][b].sum());v=int(hits[best][b].sum())
  m0=min(other,key=lambda k:mae[k][b].mean());u=mae[m0][b].mean();m=mae['local'][b].mean()
  strongest=np.stack([hits[k][samples].sum(1)for k in ctl]).max(0)
  minerr=np.stack([mae[k][samples].mean(1)for k in other]).min(0)
  ss=hits['local'][samples].sum(1)
  def hstat(k):return int(hits[k][b].sum())
  def me(k):return float(mae[k][b].mean())
  seeds={str(s):{k:hstat(f'{k}@{s}') for k in ['direct','shift','global','local','blend','qdelta']}for s in spec['seeds']}
  summary[name]=dict(data=subset_stats(y[ids],x[ids]),best_control=best,best_hits=v,hits=a,delta=a-v,relative=a/v-1 if v else None,needed=math.ceil(1.05*v),upper=int(ub[b].sum()),vs_best=ci(ss-hits[best][samples].sum(1)),vs_reselected=ci(ss-strongest),served=int(requests['local'][b].sum()),served_best=int(requests[best][b].sum()),best_point=m0,MAE_best=u,MAE=m,mae_reduction=1-m/u,mae_vs_best=ci((mae['local']-mae[m0])[samples].mean(1)),mae_vs_reselected=ci(mae['local'][samples].mean(1)-minerr),seeds=seeds)
  for k in dict.fromkeys([*pts,*probs]):
   rec={'method':k,'panel':name,'mae':'','rmse':'','brier':'','mae_on_positive':'','mae_on_zero':''}
   if k in pts:
    e=errors[k][ids];rec.update(mae=e.mean(),rmse=np.sqrt(np.mean(e**2)),mae_on_positive=e[y[ids]>0].mean(),mae_on_zero=e[y[ids]==0].mean())
   if k in probs:rec['brier']=brier[k][ids].mean()
   out.append(rec)
  for left,right in [('local',best),('local','shift'),('local','direct'),('local','half'),('local','global'),('local','local_base'),('shift','shift_base'),('qrf_base','qrf_nogap'),('qrf','qrf_base'),('hgb_base','hgb_nogap'),('hgb','hgb_base'),('mix_base','mix_nogap'),('blend','blend_base'),('local','previous_mse'),('qdelta','qdelta_base'),('local',m0)]:
   rec=dict(panel=name,method=left,control=right,delta_hits='',hit_ci='',mae_difference='',mae_ci='',different_pools='')
   if left in hits and right in hits:
    different=(targets[left][b]!=targets[right][b]) | (sets[left][b]!=sets[right][b]).any(2)
    rec.update(delta_hits=hstat(left)-hstat(right),hit_ci=ci((hits[left]-hits[right])[samples].sum(1)),different_pools=int(different.sum()))
   if left in mae and right in mae:rec.update(mae_difference=me(left)-me(right),mae_ci=ci((mae[left]-mae[right])[samples].mean(1)))
   fx.append(rec)
 emit(R/'prediction.csv',out);emit(R/'paired.csv',fx)
 # CRPS from each of three predictive distributions, plus local coefficient sensitivity.
 ls=[];rows2=[];decomp={}
 for s in spec['seeds']:
  aux=np.load(R/f'extra_{s}.npz')
  a,b,c=terms(aux['T'],aux['S'],aux['W'],y)
  h=aux['lambda'];o=np.clip(b/np.maximum(a,1e-18),0,1)
  for tag,v in [('direct',0.),('half',.5),('global',aux['oof'][0,4]),('shift',1.),('local',h),('diagnostic_oracle',o)]:
   cr=c+v*(a*v-2*b)
   assert cr.min()>-1e-9
   ls.append(dict(seed=s,method=tag,crps=cr.mean(),weight=np.mean(v),crps_new=cr[:648].mean(),crps_known=cr[648:].mean()))
  decomp[s]=h
 emit(R/'crps.csv',ls)
 for i,r in enumerate(rows):
  rows2.append(dict(id=r['id'],block=i//36,novel=r['novel'],mbj=y[i],eps_missing=x[i,-1],**{k:v[i]for k,v in pts.items()},**{f'L{k}':v[i]for k,v in decomp.items()}))
 emit(R/'individual.csv',rows2)
 m=summary['all']
 go=dict(effect=m['hits']>=m['needed'],CI=m['vs_reselected'][0]>0,coverage=m['served']>=m['served_best'],strata=all(hits['local'][b].sum()>=max(hits[k][b].sum()for k in ['direct','shift'])for b in list(slices.values())[1:]),seeds=all(u['local']>max(u[k]for k in ('direct','shift','global')) for u in m['seeds'].values()),mae=m['MAE']<=min(mae[k].mean()for k in ['direct','shift']))
 summary.update(decision='GO' if all(go.values())else 'STOP',criteria={k:bool(v)for k,v in go.items()},secondary_meets_5=bool(m['mae_reduction']>=.05),source=subset_stats(labels('reference'),inp('reference')))
 save(R/'decision.json',summary);print(m,summary['decision'])
if __name__=='__main__':main()
