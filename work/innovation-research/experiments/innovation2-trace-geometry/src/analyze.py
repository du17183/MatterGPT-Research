"""Development cross-transfer only. All statistics at the target or chemistry-system unit."""
from common import *
from score import which
cfg=load(C/'screen.json'); rng=np.random.default_rng(cfg['seed'])
def ci(x):
 x=x[np.isfinite(x)]
 return [round(float(z),5) for z in np.percentile(x,[2.5,97.5])] if len(x) else None
def auc(y,p,w):
 y=y.astype(bool);diff=p[y,None]-p[None,~y];r=(diff>0)+.5*(diff==0)
 numer=((w[:,y]@r)*w[:,~y]).sum(1);denom=w[:,y].sum(1)*w[:,~y].sum(1)
 return np.divide(numer,denom,out=np.full_like(numer,np.nan),where=denom>0)
def boot(labels):
 u,k=np.unique(labels,return_inverse=True);n=len(u)
 return np.vstack((np.ones(len(labels)),rng.multinomial(n,[1/n]*n,size=cfg['bootstrap'])[:,k]))
def neighbors(r,t,full):
 cols=[k for k in r[0] if k.startswith('e_') or (full and k.startswith('h_'))]
 def M(d):return np.array([[float(v[k])for k in cols]for v in d])
 X,Y=M(r),M(t);d=((Y[:,None,:]-X[None,:,:])/np.maximum(X.std(0),1e-9))**2
 return np.argsort(d.sum(2),axis=1,kind='stable')[:,:7]
class Panel:
 def __init__(self,j):
  self.j=j;self.F=read(A/f'W{j}_features.csv');self.ids=[v['id']for v in self.F]
  self.audit=read(A/f'W{j}_audit.csv')
  assert self.ids==[v['id']for v in self.audit]
  self.systems=[r['system']for r in self.audit];self.w=boot(self.systems)
  self.n=len(self.ids);self.index=np.arange(self.n)
  hist=read(R/f'W{j}_scores.csv')
  self.steps={i:[] for i in self.ids};self.rec={i:{}for i in self.ids}
  for v in hist:
   if v['family']=='accepted':self.steps[v['id']].append(v)
   else:self.rec[v['id']][v['action']]=v
  self.actions=list(self.rec[self.ids[0]])
  assert all(list(r)==self.actions for r in self.rec.values()) and self.actions[0]=='base'
  self.isctrl=np.array([which(k)=='control'for k in self.actions])
  self.relax=np.array([k.startswith('relax.')for k in self.actions])
  self.rev=np.array([k.startswith('relax.')and '.-'in k for k in self.actions])
  self.M={k:np.array([[float(r[k])for r in self.rec[i].values()] for i in self.ids])for k in ('strict','p65','logerr','backoff','pass_guard')}
  self.hit=self.M['strict'].astype(int);self.base=self.hit[:,0];self.chance=self.hit.max(1)-self.base
  self.accept=np.array([max([int(r['strict'])for r in self.steps[i]]+[0])for i in self.ids])
  self.other=np.array([v['id'] for v in read(R/f'W{j}_continuous.csv')if v['status'] in ('unresolved','witness')])
  self.any=np.maximum(self.hit.max(1),self.accept)
 def policy(self,tag,indices):
  picks=self.hit[self.index,indices];wins,losses=self.ids_delta(picks)
  sums={k:round(float(m[self.index,indices].sum()),7)for k,m in self.M.items()}
  diff=self.w@(picks-self.base)
  result=dict(wave=self.j,policy=tag,n=self.n,changed=int((indices!=0).sum()),strict=int(sums['strict']),gain=len(wins),loss=len(losses),net=int(diff[0]),pp_ci=ci(100*diff[1:]/self.n),p65=int(sums['p65']),mean_logerr=round(sums['logerr']/self.n,6),backoff=int(sums['backoff']),wins='|'.join(wins),losses='|'.join(losses))
  self.policies.append(result)
  for ix,act in enumerate(indices):
   self.byid[ix][tag]=self.actions[act];self.byid[ix][tag+'_hit']=picks[ix]
 def ids_delta(self,y):
  return [[i for i,u in zip(self.ids,y-self.base) if u==v]for v in [1,-1]]
 def evaluate(self,ref):
  assert not set(self.systems)&set(ref.systems) and self.actions==ref.actions
  ctrl=self.hit[:,self.isctrl].max(1);traj=self.hit[:,~self.isctrl].max(1)
  r=self.hit[:,self.relax].max(1);rev=self.hit[:,self.rev].max(1);pos=self.hit[:,self.relax&~self.rev].max(1)
  ext=np.maximum(self.any,np.isin(self.ids,self.other))
  def names(mask):return [i for i,b in zip(self.ids,mask)if b]
  res=dict(wave=self.j,n=self.n,systems=len(set(self.systems)),B3=int(self.base.sum()),need=math.ceil(self.base.sum()*1.05),best_fixed=int(self.hit.sum(0).max()),
        oracle_controls=int(ctrl.sum()),oracle_base_and_trace=int(np.maximum(self.base,traj).sum()),oracle_base_and_steps=int(np.maximum(self.base,self.accept).sum()),
        oracle_grid=int(self.any.sum()),oracle_grid_inc_vs_B3=float(self.any.sum()/self.base.sum()-1),
        exclusive=names(self.any>ctrl),continuous_outer=int(ext.sum()),unknown=names(ext>self.any),
        rescue=names(self.chance),reverse_only=names((rev==1)&(pos==0)&(self.base==0)),forward_only=names((pos==1)&(rev==0)&(self.base==0)))
  self.policies=[];self.byid=[]
  for k,i in enumerate(self.ids):
   actions=[a for a,v in zip(self.actions,self.hit[k])if v] if not self.base[k] else []
   self.byid.append(dict(wave=self.j,id=i,system=self.systems[k],band=self.audit[k]['band'],native=self.base[k],control=ctrl[k],history=traj[k],intermediate=self.accept[k],finite=self.any[k],outer=ext[k],reverse=rev[k],forward=pos[k],rescues='|'.join(actions)))
  self.policy('B3',np.zeros(self.n,int))
  for nm,mask in [('fixed_simple',self.isctrl),('fixed_all',np.ones(len(self.actions),bool))]:
   a=np.argmax(np.where(mask,ref.hit.sum(0),-1));self.policy(nm,np.full(self.n,a))
  for key in ['init','end','relax.both.-0.250','relax.both.-0.500','relax.both.+0.250']:
   self.policy(key,np.full(self.n,self.actions.index(key)))
  nn=[neighbors(ref.F,self.F,flag)for flag in [False,True]]
  for full,Z in enumerate(nn):
   label='path' if full else 'endpoints'
   scores=ref.hit[Z].sum(axis=1)
   self.policy(label+'_simple',np.argmax(np.where(self.isctrl,scores,-1),axis=1))
   self.policy(label+'_all',np.argmax(scores,axis=1))
   for k,v in enumerate(self.byid):v[label+'_7']='|'.join(ref.ids[n]for n in Z[k])
  # No oracle label enters the query features, neighbors or action choice.
  for target,Y,Yr in [('failure',1-self.base,1-ref.base),('recoverable',self.chance,ref.chance)]:
   values=[];mask=Y.astype(bool)
   for label,Z in zip(['endpoints','path'],nn):
    y=Yr[Z].sum(1);values.append(auc(Y,y,self.w))
    for k,v in enumerate(self.byid):v[label+'_'+target+'_votes']=y[k]
    if target=='recoverable':
     choose=np.argsort(-y,kind='stable')[:math.ceil(self.n/4)]
     res[label+'_top25_rescues']=int(Y[choose].sum())
   for label,v in zip(('endpoints','path','diff'),[*values,values[1]-values[0]]):
    res[target+'_'+label]=[round(float(v[0]),5),ci(v[1:]),int(np.isfinite(v[1:]).sum())]
  # Over-generous sign diagnostic: predict direction with bank votes, grant best step/channel or abstention.
  reverse=(ref.hit[:,ref.rev].max(1)-ref.base);forward=(ref.hit[:,ref.relax&~ref.rev].max(1)-ref.base)
  for label,Z in zip(('endpoints','path'),nn):
   sign=np.sign(forward[Z].sum(1)-reverse[Z].sum(1))
   optimistic=np.where(sign>0,pos,np.where(sign<0,rev,0))
   res[label+'_sign_gain']=int((optimistic*self.chance).sum())
   for k,v in enumerate(self.byid):v[label+'_sign']=int(sign[k])
  emit(R/f'W{self.j}_targets.csv',self.byid);emit(R/f'W{self.j}_policies.csv',self.policies)
  fixed=[]
  for k,a in enumerate(self.actions):
   wins,losses=self.ids_delta(self.hit[:,k])
   fixed.append(dict(wave=self.j,action=a,family=which(a),strict=int(self.hit[:,k].sum()),gain=len(wins),loss=len(losses),p65=int(self.M['p65'][:,k].sum()),abs_log_vol_error=self.M['logerr'][:,k].mean(),fallback=int(self.M['backoff'][:,k].sum())))
  emit(R/f'W{self.j}_fixed.csv',fixed)
  return res
if __name__=='__main__':
 cpu();check('locked.sha256');check('options.sha256')
 q,r=Panel(45),Panel(46)
 res=[q.evaluate(r),r.evaluate(q)]
 save(R/'summary.json',res);print(json.dumps(res,indent=1))
