from confirm import *
def permute(x,perm):
 # Permute the zero-based vertices; perm[0] is always zero.
 n=len(x);out=np.zeros_like(x);assert sorted(perm)==list(range(n)) and perm[0]==0
 for i,a in enumerate(perm):
  d=x[i,65];out[a,64:]=x[i,64:];out[a,:d]=perm[x[i,:d]-1]+1
 return out
def variants():
 rng=np.random.default_rng(4551317)
 for uid,t in panel():
  n=len(t);a=np.arange(n);rng.shuffle(a[1:])
  perm=[('original',np.arange(n)),('arbitrary',a)]
  if n%27==0:
   b=np.arange(n//27);rng.shuffle(b[1:])
   perm.append(('blocks',np.concatenate([b+j*len(b) for j in range(27)])))
  base=reference(t,[(500,20)])[500,20]
  for label,v in perm:
   u=permute(t,v)
   exp=base.copy()
   c=exp[:,:200]
   keep=c>0;c[keep]=v[c[keep]-1]+1
   orig=reference(u,[(500,20)])[500,20]
   assert np.array_equal(orig[v],exp)
   yield uid+'_'+label,u
bench(variants(),'challenge',{k:methods[k] for k in ['Join','KeyJoin','Lift']}|{'Local':(load('local'),0)},[(500,20)],7,809121,530000)

