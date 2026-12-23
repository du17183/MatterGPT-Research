from support import *
spec=read(C/'design.json')
def sg(x):return np.where(abs(x)<=1e-9,0.,np.sign(x))
def ci(x):
 return [round(float(t),6) for t in np.quantile(x,[.025,.975])]
def evaluate(s):
 tr,d=s
 y=labels(d);P,H=metadata(d);i,j=order(d);a=y[i];b=y[j]
 f=np.array([r['formula']for r in H]);e=np.array([r['el']for r in H])
 z=dict(np.load(R/f'blind_{s}.npz'))
 v=np.isfinite(z['pair_full'])
 assert np.array_equal(v,np.array([tr==d or int(r['ext'])for r in H],bool))
 names=sorted([k for k in z if not k.startswith('center_')],key=lambda k:('@'in k,k))
 K=[n for n in names if '@'not in n]
 controls=[h for h in K if h not in ('pair_full','flip','shuffle')]
 t=np.arange(1,4,.5)
 truth=sg(abs(a[:,None]-t)-abs(b[:,None]-t))
 nt=(truth!=0).sum(1)
 D=np.stack([sg(z[k])for k in names],1)
 M=np.stack([z['center_'+k]for k in names],1)
 acc=.5+.5*D*sg(a-b)[:,None]
 prx=.5+.5*D*np.sum(sg(M[:,:,None]-t)*truth[:,None,:],2)/np.maximum(1,nt)[:,None]
 assert np.all(acc[v&masks(d)['same'],names.index('point_chem')]==.5)
 assert np.allclose(sg(abs(a[:,None]-t)-abs(b[:,None]-t)),sg(a-b)[:,None]*sg((a[:,None]+b[:,None])/2-t))
 out=[];summary={};subs=masks(d,y)
 for label,mask in subs.items():
  m=v&mask
  if not m.any():continue
  u,first,inv,c=np.unique(f[m],return_index=True,return_inverse=True,return_counts=True)
  systems,unit=np.unique(e[m][first],return_inverse=True)
  assert all(systems[unit[inv]]==e[m])
  F=len(c);G=len(systems)
  def grouped(x):
   vec=np.zeros((F,x.shape[1]));np.add.at(vec,inv,x[m])
   return vec/c[:,None]
  S=grouped(acc);T=grouped(prx)
  pp,qq=S.mean(0),T.mean(0)
  for h,k in enumerate(names):
   out.append(dict(split=s,subset=label,method=k,pairs=sum(m),formulas=F,systems=G,macro=round(pp[h],8),proximity=round(qq[h],8),unweighted=round(acc[m,h].mean(),8),ties=int(sum(D[m,h]==0)),true_equal=int(sum((a[m]==b[m])))))
  if label not in ('primary','nonidentical','all_large','small','same_consistent','positive','same_spacegroup'):continue
  ia=names.index('pair_full');base=[names.index(k)for k in controls]
  rng=np.random.default_rng(spec['bootstrap_seed'])
  gsum=np.zeros((G,2*len(K)));np.add.at(gsum,unit,np.c_[S[:,:len(K)],T[:,:len(K)]])
  sel=rng.multinomial(G,np.ones(G)/G,size=spec['resamples']).astype(float)
  Hs=sel@gsum/(sel@np.bincount(unit))[:,None]
  o=dict(pairs=int(m.sum()),formula=F,systems=G,under30=G<30)
  for typ,means,sims in [('sign',pp,Hs[:,:len(K)]),('target',qq,Hs[:,len(K):])]:
   best=base[np.argmax(means[base])]
   w=dict(main=round(means[ia],6),interval=ci(sims[:,ia]),best=K[best],best_value=round(means[best],6),
          reselect=ci(sims[:,ia]-sims[:,base].max(1)))
   for ib in base:
    w[K[ib]]=[round(means[ia]-means[ib],6)]+ci(sims[:,ia]-sims[:,ib])
   w['byseed']={str(sd):[round(means[names.index(h+'@'+str(sd))],6)for h in ['pair_full','pair_quotient','point_full']]for sd in spec['seed']}
   o[typ]=w
  summary[label]=o
  if label=='primary':
   print(s,o['pairs'],F,G,*[o['sign'][k]for k in ('main','interval','best','best_value','reselect','pair_quotient')],flush=True)
 emit(R/f'metrics_{s}.csv',out);save(R/f'ci_{s}.json',summary)
 emit(R/f'traces_{s}.csv',[dict(r,ga=a[h],gb=b[h],sign=sg(a[h]-b[h]),usable_queries=nt[h],primary=int(subs['primary'][h]),
         **{k:z[k][h]for k in K},**{'target_'+k:prx[h,L]for L,k in enumerate(K)})for h,r in enumerate(H)if v[h]])
if __name__=='__main__':
 for s in sys.argv[1:]:evaluate(s)
