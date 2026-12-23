"""Bounded linear corrections to frozen expected hits. All outputs locked before test scoring."""
from crossfit import *
from scipy.special import expit,softmax,logsumexp
import time
rho=plan['rho']
def features(data,X):
 prob={k:v[...,1] for k,v in data.items() if v.ndim==5}
 p=prob['blend']
 winners,b=top3(p)
 def scores(v):return np.take_along_axis(np.broadcast_to(v,p.shape),winners,axis=-1)
 z=scores(p)
 fs={}
 for key,v in prob.items():fs[key]=scores(v).sum(-1)
 fs.update(top=z[...,0],mid=z[...,1],last=z[...,2],uni=(z*(1-z)).sum(-1),any=1-(1-z).prod(-1),rest=p.sum(-1)-b)
 fs['disagree']=scores(np.stack([prob[k]for k in ['RF','ET','HGB','emp']]).std(0)).sum(-1)
 fs['low']=scores(data['blend'][...,0]).sum(-1)
 fs['imbalance']=scores(abs(data['blend'][...,0]-data['blend'][...,2])).sum(-1)
 fs['gaperr']=scores(-data['residual']).mean(-1)
 fs['lowerr']=scores(-data['opt']).mean(-1)
 fs['lowbias']=scores(np.clip(X[:,:,:,0][:,:,None,:]-centers[:,None],-4.,4.)).mean(-1)
 fs['zero']=scores((X[:,:,:,0][:,:,None,:]<=0.001)*1.).mean(-1)
 fs['price']=b*centers
 for i,n in [(1,'energy'),(2,'density'),(3,'size'),(4,'spacegroup'),(5,'species'),(10,'electronegativity')]:
  fs['joint_'+n]=(scores(X[:,:,:,i][:,:,None,:])*z).sum(-1)
 D=np.stack(list(fs.values()),-1)
 assert np.isfinite(D).all()
 return b,D,winners,list(fs)
def train_panel(s):
 pack=dict(np.load(A/f'oof_{s}.npz'));k,order=pack.pop('ix'),pack.pop('reblocks')
 idx=k.reshape(-1,6)[order]
 X=np.load(A/'reference.npy')[idx];y=labels('reference')[idx]
 data={key:v.reshape((-1,6)+v.shape[1:])[order].swapaxes(2,3)for key,v in pack.items()}
 b,f,u,names=features(data,X)
 T=cls(y[:,:,None,:],centers[:,None])==1
 gains=np.take_along_axis(T,u,axis=-1).sum(-1)
 # Column labels relative to current baseline matching. Identity is the base action.
 ref=correct(b)
 def reordercols(z):return z[np.arange(len(b))[:,None,None],ix[None,:,None],ref[:,None,:]]
 b,f,y=map(reordercols,(b,f,gains))
 assert np.allclose(np.trace(b,axis1=1,axis2=2),totals(b).max(-1))
 return b,f,y,names
def eval_panel(split):
 X=np.load(A/(split+'.npy')).reshape(-1,6,6,178)
 return features(dict(np.load(A/(split+'_matrix.npz'))),X)
P=np.eye(6)[perms].reshape(720,36)
length=(perms!=ix).sum(1)
def build_loss(y,key,s):
 b=len(y);v=y.reshape(b,36)@P.T
 if key=='spo':
  best=v==v.max(-1,keepdims=True);a=best/best.sum(-1,keepdims=True)
 elif key=='list':a=softmax(v/spec['list_temperature'],axis=1)
 elif key!='mse':
  sel={'full':np.arange(1,720),'swap':np.where(length==2)[0],'cycle':np.where(single)[0],'random409':np.sort(np.random.default_rng(s).choice(np.arange(1,720),409,replace=False))}[key]
  diff=v[:,sel]-v[:,[0]]
  op=(P[sel]-P[0])/(np.sqrt(2*length[sel,None])*spec['temperature'])
  weights=abs(diff)/np.maximum(abs(diff).sum(1,keepdims=True),1.)
  sign=-np.sign(diff)
 def fun(m):
  r=m.reshape(b,36)
  if key=='mse':
   e=m-y;return float((e**2).sum()/b),2*e/b
  if key in ['list','spo']:
   z=r@P.T
   if key=='spo':
    alt=2*z-v;arg=alt.argmax(-1)
    return float(np.mean(alt.max(-1)-(a*alt).sum(1))),2*(P[arg]-a@P).reshape(m.shape)/b
   temp=spec['list_temperature'];zz=z/temp
   return float((logsumexp(zz,axis=1)-(zz*a).sum(-1)).mean()),((softmax(zz,axis=1)-a)@P).reshape(m.shape)/(b*temp)
  logits=(r@op.T)*sign
  return float((weights*np.logaddexp(0.,logits)).sum()/b),((weights*sign*expit(logits))@op).reshape(m.shape)/b
 return fun
def fit(key,s,B0,X,Y):
 start=time.perf_counter();fun=build_loss(Y,key,s)
 w=np.zeros(X.shape[-1]);m=w.copy();v=w.copy();log=[]
 for t in range(1,spec['steps']+1):
  r=np.tanh(X@w);L,G=fun(B0+rho*r)
  grad=X.reshape(-1,len(w)).T@(rho*(1-r*r)*G).ravel()+spec['regularization']*w
  if t in [1,10,20,40,60,spec['steps']]:
   log.append(dict(seed=s,method=key,step=t,unreg_loss=L,norm_grad=np.linalg.norm(grad),norm_w=np.linalg.norm(w)))
  m=.9*m+.1*grad;v=.999*v+.001*grad*grad
  w-=spec['learning_rate']*(m/(1-.9**t))/(np.sqrt(v/(1-.999**t))+1e-8)
 assert np.isfinite(w).all()
 return w,log,time.perf_counter()-start
def validate():
 assert len(parts)==720 and len(np.where(single)[0])==409 and sum(length==2)==15
 rnd=np.random.default_rng(321);y=rnd.integers(0,4,(4,6,6));v=rnd.normal(size=y.shape);d=rnd.normal(size=y.shape)
 results=[]
 for name in spec['ablations']:
  fn=build_loss(y,name,321);z,g=fn(v)
  h=1e-6;numeric=(fn(v+h*d)[0]-fn(v-h*d)[0])/(2*h)
  err=abs(numeric-float((g*d).sum()));assert err<1e-7,(name,err)
  results.append(dict(loss=name,dir_error=err))
 save(R/'gradients.json',results)
def main():
 check('screen.sha256');check('design.sha256')
 assert load(R/'ceiling.json')['release'] and not (A/'test_labels.csv').exists()
 validate();log=[];cost=[];models={}
 inputs={s:eval_panel(s)for s in ('dev','confirm','test')};out={k:{}for k in inputs}
 for s in plan['seeds']:
  b,f,y,names=train_panel(s)
  mu=f.mean((0,1,2));sd=np.maximum(f.std((0,1,2)),1.e-6)
  def norm(x):return np.clip((x-mu)/sd,-5,5)
  X=norm(f);models[str(s)+'_mu']=mu;models[str(s)+'_sd']=sd
  for name in spec['ablations']:
   w,trace,dt=fit(name,s,b,X,y);log+=trace;k=f'{name}_{s}'
   cost.append(dict(seed=s,method=name,batches=len(b),parameters=len(w),seconds=dt))
   models[k]=w
   for part,(base,D,W,n) in inputs.items():
    assert n==names
    out[part][k]=base+rho*np.tanh(norm(D)@w)
   print(k,round(dt,3),flush=True)
 for part,data in out.items():
  for key in spec['ablations']:
   data[key]=np.mean([data[f'{key}_{s}']for s in plan['seeds']],axis=0)
  np.savez_compressed(R/(part+'_blind.npz'),**data)
 np.savez_compressed(R/'models.npz',**models);save(C/'features.json',names);emit(R/'training.csv',log);emit(R/'cost.csv',cost)
if __name__=='__main__':
 with threadpool_limits(limits=1):main()
