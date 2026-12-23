from operations import *
from scipy.optimize import _lbfgsb,least_squares
from stage2_residual import Stage2Residual
from time import process_time
def direct(a,pr,dec,x,opt,cache=None,folder=D0/'build/work',label='test',limit=15000):
 if a=='Q':return Qsolver('T',pr,dec,x,opt,None,None,folder,label)
 if a=='B':return solve47('B',pr,dec,x,opt,None,cache,folder,label)
 t=clock();n=len(x);lo,hi=np.array(opt['bounds']).T
 if a=='TRF':
  assert pr=='native'
  r=Stage2Residual(dec.func,opt['args'])
  xraw=x;x=np.clip(x,lo,hi);clipped=bool(np.any(x!=xraw));f0=r.scalar(x)
  ans=least_squares(r.fun,x,jac=r.jac,bounds=(lo,hi),method='trf',max_nfev=120,ftol=1e-9,xtol=1e-9,gtol=5e-6)
  z=ans.x;y=r.scalar(z);v,_,_,J=r.terms(z,derivatives=True)
  fallback=bool(not ans.success or not np.isfinite(y) or y>f0 or abs(y-v@v)>1.e-12*max(1.,abs(y)))
  h=dict(clipped=clipped,fallback=fallback,fun=int(ans.nfev),jac=int(ans.njev),native_checks=r.native_calls,reason=ans.message,first_pass=float(y))
  if fallback:
   (z,y,info),b=direct('B',pr,dec,xraw,opt,cache,folder,label)
   h['fallback_b3']=b
  else:info=dict(grad=2*(J.T@v),nit=ans.nfev,funcalls=r.value_calls+r.native_calls,task=str(ans.message),warnflag=0)
  return (z,y,info),dict(solver_s=clock()-t,objective=float(y),x_end=digest(z),task=str(info['task']),**h)
 hard=pr=='hard';budget=Cap(limit if hard else 10**9)
 q=MapExact(opt,dec);engine=Engine(q) if a in codes else None
 first=None;accepted=None;nit=0;states=hashlib.sha256();values=[]
 def fg(z):
  nonlocal first
  budget.take(n+1)
  st=steps(z,lo,hi,opt['epsilon'])
  if engine is None:
   pts=np.repeat(z[None,:],len(z)+1,axis=0);np.fill_diagonal(pts[1:],st)
   v=qn(q,*geometry(q.c,pts,'Y'))
  else:v=engine.call(a,z,st)
  y=float(v[0]);g=(v[1:]-y)/(st-z)
  assert np.isfinite(y) and np.isfinite(g).all()
  budget.complete(n+1);values.append(v)
  if first is None:first=z.copy(),y,g.copy()
  return y,g
 orig=_lbfgsb.setulb
 def watch(*b):
  nonlocal accepted,nit
  orig(*b)
  if b[11][0]==1:
   accepted=b[1].copy(),float(b[5]),b[6].copy();nit+=1
  record0=(tuple(map(int,b[11])),digest(b[1]),float(b[5]),digest(b[6]),tuple(map(int,b[12])),tuple(map(int,b[14])))
  states.update(repr(record0).encode())
 _lbfgsb.setulb=watch
 try:
  z,y,info=SOLVER(fg,x,**(opt|dict(approx_grad=False,args=(),maxfun=10**9 if hard else opt.get('maxfun',15000)//(n+1))))
 except Deny:
  z,y,g=accepted or first or (x,None,np.full_like(x,np.nan))
  info=dict(grad=g,nit=nit,task='PHYSICAL_BUDGET_ATOMIC_FG' if first else 'PHYSICAL_BUDGET_BEFORE_INITIAL_FG',warnflag=1)
 finally:_lbfgsb.setulb=orig
 assert budget.billed==budget.done==len(values)*(n+1) and not budget.outstanding
 info['funcalls']=budget.done
 h=dict(physical=budget.done,fg=len(values),denied=budget.denied,states=states.hexdigest(),objective_sha=digest(np.concatenate(values) if values else []),x_end=digest(z),final_grad=digest(info['grad']),f_sha=digest(y) if y is not None else None,task=str(info['task']),warn=int(info['warnflag']),nit=int(info['nit']),objective=None if y is None else float(y),solver_s=clock()-t)
 return (z,y,info),h
def test():
 dec=core.SLICES(relax_model='none');cache=Shared()
 print(threadpool_info(),flush=True)
 rng=random.Random(22522);seq=cases()
 arms=['Q','QY','Dense','Slots','Col','Replay','TRF','B']
 for arm in arms:
  x,opt,meta=get(seq[0]);direct(arm,'native',dec,x,opt,cache)
 with open('raw/solver.csv','w') as f:
  for rep in range(3):
   rng.shuffle(seq)
   for ix,case in enumerate(seq):
    x,opt,meta=get(case)
    prs=['native','hard'];rng.shuffle(prs)
    for pr in prs:
     ref=case[5][pr];rng.shuffle(arms)
     for order,arm in enumerate(arms):
      if arm=='TRF' and pr=='hard':continue
      t=clock();u=process_time()
      _,h=direct(arm,pr,dec,x,opt,cache,label=case[1])
      cpu=process_time()-u;dt=clock()-t
      errors=[k for k in keys if h.get(k)!=ref[k]]
      if errors and arm!='TRF':print(case[1],pr,arm,errors,flush=True)
      record(f,meta|dict(arm=arm,protocol=pr,rep=rep,ix=ix,order=order,wall_s=dt,core_s=cpu,exact=int(not errors) if arm!='TRF' else '',differ='|'.join(errors) if arm!='TRF' else '',same_x=int(h['x_end']==ref['x_end']))|{k:h.get(k) for k in keys+['objective','fallback','jac','fun','first_pass','reason','clipped']})
    f.flush()
    if ix%16==0:print(rep,ix,flush=True)
if __name__=='__main__':test()
