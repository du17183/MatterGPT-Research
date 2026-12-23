from family import *
def reach(y,L,U):
 # Relax a single shared coefficient into a box of probabilities per candidate and target.
 # An edge can use triple S only if all S upper bounds beat every non-S lower bound.
 ix=np.arange(6)
 h=abs(y.reshape(-1,6,1,6)-centers[:,None])<=width
 out=[]
 for h0,l,u in zip(h,L,U):
  cap=top3(u)[1];floor=top3(l)[1]
  other=np.array([np.setdiff1d(ix,q)for q in tri])
  good=u[...,tri].min(-1)+1e-10>=l[...,other].max(-1)
  assert good.any(-1).all()
  best=np.where(good,h0[...,tri].sum(-1),-1).max(-1)
  feasible=np.broadcast_to(floor,(720,6,6)).copy()
  feasible[np.arange(720)[:,None],ix,perms]=cap[ix,perms]
  # If even the most favorable box corner cannot make this assignment optimal, exclude it.
  opt=feasible[:,ix,perms].sum(2).max(1)
  keep=cap[ix,perms].sum(1)+1e-9>=opt
  assert keep.any()
  out.append(dict(relaxed=int(best[ix,perms[keep]].sum(1).max()),all=int(np.minimum(3,h0.sum(2))[ix,perms].sum(1).max()),possible=int(keep.sum())))
 return out
def run():
 check('screen.sha256');assert not (A/'fresh_labels.csv').exists()
 X=inp('reference');Y=labels('reference')
 blocks=[];table=[];raw=[];err=[];np.seterr(invalid='raise')
 for n in oldsets:
  Z=inp(n);y=labels(n)
  T,S,W=pair(X,Y,Z,seed)
  p,q=event(T,W),event(S,W)
  x,z=median(T,W),median(S,W)
  e=np.stack([abs(y-x),abs(y-z),np.maximum(0,abs(y-(x+z)/2)-abs(x-z)/2)],1)
  assert np.all(e[:,2]<=e[:,:2].min(1)+1e-10)
  err.append(e)
  a,b,c=terms(T,S,W,y);t=np.clip(b/np.maximum(a,1.e-20),0,1)
  cr=np.stack([c,a-2*b+c,c+t*(a*t-2*b)],1)
  assert cr.min()>-1e-10 and np.all(cr[:,2]<=cr[:,:2].min(1)+1e-10)
  u=reach(y,*[reorder({'p':f(p,q)})['p'] for f in [np.minimum,np.maximum]])
  for k,v in enumerate(u):blocks.append(dict(split=n,block=k,**v))
  for m in (p,q,(p+q)/2):
   assert all(w['relaxed']>=v for w,v in zip(u,score(y,*action(m)).sum(1)))
  hist=max(int(v['total'])for v in read(A/f'{n}_scores.csv')if not any(v['method'].endswith('_'+str(s))for s in spec['seeds']))
  h0,h1=[int(score(y,*action(m)).sum())for m in (p,q)]
  table.append(dict(split=n,n=len(y),previous=hist,direct=h0,shift=h1,best=max(h0,h1,hist),relaxed=sum(v['relaxed']for v in u),all=sum(v['all']for v in u),mae0=e[:,0].mean(),mae1=e[:,1].mean(),mae_floor=e[:,2].mean(),crps0=cr[:,0].mean(),crps1=cr[:,1].mean(),crps_floor=cr[:,2].mean()))
  for i,r in enumerate(read(A/f'{n}.csv')):
   raw.append(dict(split=n,id=r['id'],opt=r['opt'],mbj=y[i],direct=x[i],shift=z[i],mae_floor=e[i,2],optimal_crps_alpha=t[i],crps_min=cr[i,2]))
 m=np.vstack(err).mean(0);total={k:sum(v[k]for v in table)for k in ['best','relaxed','all','n']}
 total.update(MAE=m.tolist(),max_reduction=1-m[2]/m[:2].min(),required=math.ceil(1.05*total['best']))
 passed=total['max_reduction']>=.05 and total['relaxed']>=total['required']
 emit(R/'old_blocks.csv',blocks);emit(R/'old_oracle.csv',raw)
 save(R/'upper.json',dict(rows=table,summary=total,release=bool(passed)));print(table);print(total,passed)
if __name__=='__main__':run()
