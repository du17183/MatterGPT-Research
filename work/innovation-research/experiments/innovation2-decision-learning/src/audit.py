"""Independent checks and post hoc diagnostics; no selection from these results."""
from model import *
from collections import Counter
def center(z):return z-z.mean(1,keepdims=True)-z.mean(2,keepdims=True)+z.mean((1,2),keepdims=True)
def corr(u,v):return float(np.corrcoef(u.ravel(),v.ravel())[0,1])
def verify():
 verify_archive();check('sealed.sha256');check('design.sha256');check('screen.sha256')
 net=dict(np.load(R/'models.npz'));checks=[];changes=[];diag=[]
 for s in plan['seeds']:
  ft=read(A/f'folds_{s}.csv');assert len(ft)==len(set(r['system']for r in ft))==968
  assert Counter(r['fold'] for r in ft)=={'0':216,'1':216,'2':252,'3':252,'-1':32}
  b,x,t,cols=train_panel(s)
  assert t.shape==(416,6,6)
  # Directly form each of the 720 permutations for an OOF example.
  for u in [0,67,173,371]:
   for m,parts0 in zip(perms,parts,strict=True):
    assert sum(t[u,i,k]-t[u,i,i] for i,k in enumerate(m))==sum(t[u,i,v[i]]-t[u,i,i] for v in parts0 for i in range(6))
  xx=np.clip((x-net[str(s)+'_mu'])/net[str(s)+'_sd'],-5,5)
  for method in ['cycle','full','random409']:
   select0={'cycle':np.where(single)[0],'full':np.arange(1,720),'random409':np.sort(np.random.default_rng(s).choice(np.arange(1,720),409,replace=False))}[method]
   w=net[f'{method}_{s}'];pred=b+rho*np.tanh(xx@w)
   v,G=build_loss(t,method,s)(pred)
   # Independent direct sums; not using P. Only inspect representative blocks.
   test=np.array([0,67,173,371])
   q=0
   for u in test:
    d=totals(t[u:u+1])[0,select0]-np.trace(t[u]);f=pred[u,ix,perms[select0]].sum(1)-np.trace(pred[u])
    q+=float(np.average(np.logaddexp(0.,-np.sign(d)*f/(spec['temperature']*np.sqrt(2*length[select0]))),weights=abs(d))) if abs(d).sum() else 0.
   f=build_loss(t[test],method,s)
   assert abs(q/len(test)-f(pred[test])[0])<1e-10
   # Directional finite differences through entire residual mapping.
   d0=np.random.default_rng(s).normal(size=len(w));d0/=np.linalg.norm(d0)
   def obj(vec):return build_loss(t[test],method,s)(b[test]+rho*np.tanh(xx[test]@vec))[0]
   g=build_loss(t[test],method,s)(pred[test])[1]
   dr=rho*(1-np.tanh(xx[test]@w)**2)*(xx[test]@d0)
   err=abs((obj(w+1e-6*d0)-obj(w-1e-6*d0))/(2e-6)-(g*dr).sum())
   assert err<1e-7
   checks.append(dict(seed=s,method=method,comparisons=len(select0),weights_distance=float(np.linalg.norm(w-net[f'cycle_{s}'])),weights_corr=corr(w,net[f'cycle_{s}']),direct_error=err))
 emit(R/'training_checks.csv',checks)
 for split in ['dev','confirm','test']:
  B0,Y,_,U=packy(split,dict(np.load(A/f'{split}_matrix.npz')))
  v=dict(np.load(R/f'{split}_blind.npz'));f=read(R/f'{split}_scores.csv')
  claims={r['method']:int(r['total'])for r in f}
  n=len(Y);pred0=correct(B0)
  direct={}
  for name,M in v.items():
   pp=correct(M)
   assert np.allclose(totals(M).max(1),M[np.arange(n)[:,None],ix,pp].sum(1))
   def reached(PM):return Y[np.arange(n)[:,None],ix,PM].sum(1)
   assert reached(pp).sum()==claims[name]
   direct[name]=reached(pp)
   if name in spec['ablations']:
    diag.append(dict(panel=split,method=name,changed_vs_blend=int((pp!=pred0).sum()),changed_vs_cycle=int((pp!=correct(v['cycle'])).sum()),centered_score_vs_baseline=corr(center(M),center(B0)),centered_delta_vs_base=corr(center(M-B0),center(B0)),centered_delta_vs_cycle=corr(center(M-B0),center(v['cycle']-B0)),minimum_gap=float(np.diff(np.sort(totals(M))[:,-2:]).min())))
  j=read(R/(split+'_blocks.csv'));prior=read(A/f'{split}_policies.csv')if split!='test'else []
  for r in prior:
   if 'own_'+r['method'] in claims:assert int(r['hits'])==claims['own_'+r['method']]
  for i,bv in enumerate(j):
   assert all(int(bv[vv])==direct[vv][i] for vv in direct)
   changes.append(dict(split=split,block=i,blend=int(bv['own_blend']),mse=int(bv['mse']),cycle=int(bv['cycle']),cycle_vs_mse=int(bv['cycle'])-int(bv['mse']),cycle_vs_blend=int(bv['cycle'])-int(bv['own_blend']),ensemble_oracle=max(int(bv[m])for m in spec['ablations']),all_refits_oracle=max(int(bv[m])for m in v),fixed=int(bv['conditional_upper'])))
 emit(R/'diagnostics.csv',diag);emit(R/'increment.csv',changes)
 for split in ('dev','confirm','test'):
  print(split,{k:sum(r[k]for r in changes if r['split']==split)for k in ['cycle','mse','ensemble_oracle','all_refits_oracle','fixed']})
 print('Archive, disjoint chemistry, gradient, direct permutation, selected triples, and old static scores verified')
if __name__=='__main__':verify()
